'use strict';
const {execFileSync}=require('node:child_process');
const path=require('node:path');
const binary=path.resolve(__dirname,'..','particles');
for(const count of [256,512,1024,2048]){
  const runs=[];let last;
  for(let i=0;i<5;i++){
    last=JSON.parse(execFileSync(binary,[String(count),'600','77','0.65','bench'],{encoding:'utf8',timeout:15000}));
    if(!last.valid)throw Error('Invalid simulation');
    runs.push(last.compute_ns/1e6);
  }
  runs.sort((a,b)=>a-b);
  console.log(JSON.stringify({count,ticks:600,median_ms:runs[2],runs_ms:runs,collisions:last.collisions,valid:last.valid}));
}
