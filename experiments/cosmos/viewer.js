// node viewer.js RUN_DIRECTORY NEW_FILE.html
const fs = require('node:fs')
const path = require('node:path')
const {deflateSync} = require('node:zlib')
const {createHash} = require('node:crypto')
const [, , dir, output] = process.argv
if (!dir || !output) throw Error('Usage: node viewer.js RUN_DIRECTORY NEW_FILE.html')
const future = fs.existsSync(path.join(dir,'state_80'))
const has64 = fs.existsSync(path.join(dir,'blood-64m'))
const has32 = fs.existsSync(path.join(dir,'blood-32m'))
const sizes = has64 ? [32,64] : has32 ? [16,32] : [8,16]
const large = has64 || has32 || fs.existsSync(path.join(dir,'blood-8m'))
const scaling = large || fs.existsSync(path.join(dir,'blood-1m'))
const mode = future ? "future16" : scaling ? 'scale' : fs.existsSync(path.join(dir,'D_032.bin')) ? 'full' : 'smoke'
const reference = require('./reference.json')[mode]
let matches = true
function read(name) {
  const b = fs.readFileSync(path.join(dir,name))
  if (createHash('sha256').update(b).digest('hex') !== reference[name]) matches = false
  return b
}
const center = future || scaling ? [] : read('S.txt').toString().split('\n')[0].split(/\s+/).slice(2,5).map(Number)
if (!future && !scaling && (center.length !== 3 || !center.every(Number.isFinite))) throw Error('Invalid S.txt')
let peak = 0
const frames = Array.from({length:future?17:mode==='full'?33:9},(_,i)=>{
  const pair = (future ? [64,64+i] : large ? sizes.map(n=>n+'m') : scaling ? ['1m','4m'] : ['M','D']).map(p=>{
    if (future) {
      const b=fs.readFileSync(path.join(dir,'M_'+String(p).padStart(3,'0')+'.bin'))
      if (b.length!==640008 || b.readUInt32LE(4)!==400) throw Error('Invalid frame')
      let mass=0
      for(let j=8;j<b.length;j+=4){const x=b.readFloatLE(j);mass+=x;peak=Math.max(peak,x)}
      if(mass!==64000000) throw Error('Invalid total mass')
      return b
    }
    if (scaling) {
      const file = 'M_'+String(i).padStart(3,'0')+'.bin'
      const b = fs.readFileSync(path.join(dir,'blood-'+p,file))
      if (!large && !b.equals(fs.readFileSync(path.join(dir,'rust-'+p,file)))) matches = false
      if (b.length!==640008 || b.readUInt32LE(4)!==400) throw Error('Invalid frame')
      for(let j=8;j<b.length;j+=4) peak=Math.max(peak,b.readFloatLE(j))
      return b
    }
    const b = read(p+'_'+String(i).padStart(3,'0')+'.bin')
    if (b.length!==640008 || b.readUInt32LE(4)!==400) throw Error('Invalid frame')
    for(let j=8;j<b.length;j+=4) peak=Math.max(peak,b.readFloatLE(j))
    return b
  })
  if(!future && pair[0].readFloatLE()!==pair[1].readFloatLE()) throw Error('Epoch mismatch')
  return pair
})
const data = frames.map(([m,d])=>[d.readFloatLE(),...[m,d].map(b=>{
  const out=Buffer.alloc(160000)
  for(let i=0;i<out.length;i++) out[i]=Math.round(255*Math.log1p(b.readFloatLE(8+i*4))/Math.log1p(peak))
  return deflateSync(out).toString('base64')
})])
fs.writeFileSync(output,`<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>BloodSim · T-66</title>
<style>
*{box-sizing:border-box}body{margin:4vh auto;padding:0 4vw;max-width:1120px;background:#090e18;color:#f4f6fc;font:16px/1.5 system-ui}
header,section,footer,nav{display:flex;align-items:center;justify-content:space-between;gap:18px}header{color:#88ded8;letter-spacing:2px;font:14px monospace}
h1{font-size:clamp(24px,4vw,36px);margin:18px 0 3px}p,small,label{color:#a7b8cc}p{margin:0 0 18px}
article{flex:1;min-width:0}canvas{width:100%;display:block;border:1px solid #293748;margin:7px 0 0}b{font-weight:550}
button,select{background:#192838;color:white;border:0;border-radius:6px;padding:10px;font:inherit}button{background:#86e2d2;color:#041620;min-width:94px;cursor:pointer}
nav{margin:18px 0;flex-wrap:wrap}input{accent-color:#86e2d2}input[type=range]{flex:1;min-width:80px}output{font:15px monospace}footer{flex-wrap:wrap}i{display:inline-block;width:90px;height:7px;background:linear-gradient(90deg,#050912,#2469a6,#58e1d3,#ffe19a,#fff)}
@media(max-width:640px){section{display:block}article{margin:16px 0}nav{gap:8px}header{font-size:12px}}
</style>
<header>BLOODSIM / T-66<span>${mode.toUpperCase()} · 20261001</span></header>
<h1>${future?'Как меняется структура после a = 1':large?sizes.join(' и ')+' миллионов частиц':scaling?'Миллион и четыре миллиона частиц':'Формирование гало'}</h1>
<p>${future?'16 млн частиц · 50 сопутствующих Мпк · слева исходная эпоха, справа продолжение расчёта.':scaling?'Один объём, одинаковое поле возмущений и сетка 256³. На обеих панелях показан расчёт Blood.':'Белый квадрат отмечает область проекции вокруг выбранного гало.'}</p>
<section><article><b>${future?'Шаг 64 · a = 1':large?sizes[0]+' 000 000 · 50 Мпк':scaling?'1 000 000 · 50 Мпк':'Весь объём · 50 Мпк'}</b><canvas width="400" height="400"></canvas></article>
<article><b id="right">${future?'Продолжение':large?sizes[1]+' 000 000 · 50 Мпк':scaling?'4 000 000 · 50 Мпк':'Область гало · 12,5 Мпк'}</b><canvas width="400" height="400"></canvas></article></section>
<nav><button id="play">Пуск</button><input id="pos" aria-label="Кадр" type="range" min="0" max="${data.length-1}" value="${data.length-1}">
<select aria-label="Кадров в секунду" title="Кадров в секунду" id="speed"><option>2</option><option selected>5</option><option>10</option></select><output id="epoch"></output></nav>
<footer><label><input id="grid" type="checkbox" checked> Границы секторов XY</label><small>Масса на пиксель · 0 <i></i> ${peak} квантов · лог. шкала</small></footer>
<p><small>${future?'На обеих картах единая шкала массы. Кнопка «Пуск» повторяет шаги 64–80. Масштабный фактор a показывает, во сколько раз выросли физические расстояния при неизменных сопутствующих координатах.':large?'Показана проекция массы на плоскость XY. В каждом расчёте 64 шага.':scaling?(matches?'Все 18 карт совпали с Rust побайтно.':'Есть различия с Rust.'):matches?'Карты и сводка совпали с эталоном C++.':'Есть отличия от эталона C++.'} ${mode==='smoke'?'На малом разрешении превышен допуск по положению гало.':''}</small></p>
<script>
const future=${future},frames=${JSON.stringify(data)},center=${JSON.stringify(center)}
const el=id=>document.getElementById(id),pos=el('pos'),play=el('play'),grid=el('grid')
const ctx=[...document.querySelectorAll('canvas')].map(c=>c.getContext('2d'))
const colors=[[5,9,18],[36,105,166],[88,225,211],[255,225,154],[255,255,255]]
const lut=Array.from({length:256},(_,i)=>{
 const t=i*4/255,k=Math.min(3,Math.floor(t))
 return [...colors[k].map((x,j)=>Math.round(x+(colors[k+1][j]-x)*(t-k))),255]
})
async function unpack(s){
 const stream=new Blob([Uint8Array.from(atob(s),x=>x.charCodeAt(0))]).stream().pipeThrough(new DecompressionStream('deflate'))
 const a=new Uint8Array(await new Response(stream).arrayBuffer()),im=new ImageData(400,400)
 for(let i=0;i<a.length;i++)im.data.set(lut[a[i]],i*4)
 return im
}
let timer,rev=0
async function draw(){
 const id=++rev,n=+pos.value,[a,m,d]=frames[n],images=await Promise.all([unpack(m),unpack(d)])
 if(id!==rev)return
 ctx.forEach((c,j)=>c.putImageData(images[j],0,0))
 for(const c of (center.length?[ctx[0]]:ctx)){c.lineWidth=1
 if(grid.checked){
 c.strokeStyle='#c9ddec66'
 for(let i=100.5;i<400;i+=100){c.beginPath();c.moveTo(i,0);c.lineTo(i,400);c.moveTo(0,i);c.lineTo(400,i);c.stroke()}
 }
 }
 const c=ctx[0]
 if(center.length) for(const width of [4,2]){ c.lineWidth=width;c.strokeStyle=width===4?'#081522':'white'
 for(const x of [-400,0,400])for(const y of [-400,0,400])c.strokeRect(x+8*center[0]-50,y+8*center[1]-50,100,100)}
 if(future){
   el('right').textContent='Шаг '+(64+n)+' · a = '+a.toFixed(3)
   el('epoch').textContent='Шаг '+(64+n)+' / 80'
 }else el('epoch').textContent='Шаг '+n*8+' / '+(+pos.max*8)+'   a = '+a.toFixed(3)+'   z = '+(1/a-1).toFixed(2)
}
function stop(){clearInterval(timer);timer=null;play.textContent='Пуск'}
function start(){play.textContent='Пауза';timer=setInterval(()=>{if(pos.value===pos.max)return stop();pos.value=+pos.value+1;draw()},1000/+el('speed').value)}
play.onclick=()=>{if(timer)return stop();if(pos.value===pos.max){pos.value=0;draw()}start()}
el('speed').onchange=()=>{if(timer){stop();start()}}
pos.oninput=()=>{stop();draw()};grid.onchange=draw;draw()
</script></html>`,{flag:'wx'})
