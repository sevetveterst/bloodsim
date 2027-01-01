'use strict';
const assert=require('node:assert/strict');
const path=require('node:path');
const {execFileSync}=require('node:child_process');
const bin=path.resolve(__dirname,'..','particles');
const args=['512','360','77','0.65','replay'];
const run=(solver)=>JSON.parse(execFileSync(bin,[...args,solver],{encoding:'utf8',maxBuffer:8*1024*1024,timeout:15000}));
const a=run('grid'),b=run('grid'),reference=run('pairs');
assert.equal(reference.valid,true);
assert.deepEqual(a.frames,reference.frames);
assert.equal(a.collisions,reference.collisions);
assert.equal(a.valid,true);assert.equal(b.valid,true);
assert.equal(a.frames.length,361);assert.equal(b.frames.length,361);
assert.deepEqual(a.frames,b.frames);assert.equal(a.collisions,b.collisions);
for(const frame of a.frames){assert.equal(frame.length,a.count*2);for(let i=0;i<frame.length;i++){assert(Number.isInteger(frame[i]));assert(frame[i]>=30 && frame[i]<=(i%2?5370:9570));}}
assert.notDeepEqual(a.frames[0],a.frames[360]);
console.log('PASS: identical replay coordinates, finite bounded positions and motion.');
