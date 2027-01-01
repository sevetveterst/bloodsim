'use strict';
const fs = require('node:fs');
const assert = require('node:assert/strict');
const path = require('node:path');
const {execFileSync} = require('node:child_process');
process.chdir(path.join(__dirname, '..'));
const count=512, ticks=1800;
const demos=[], rows=[];
for (const law of ['compact','flat']) {
  for (const spin of [0,0.025,0.05,0.075]) {
    for (const seed of [77,42,2007]) {
      const run=()=>execFileSync('./particles',[count,ticks,seed,spin,'collapse',law].map(String),
        {encoding:'utf8',maxBuffer:16*1024*1024,timeout:30000});
      const json=run();
      if(seed===77) assert(json===run(),'Non-repeatable collapse');
      const {frames}=JSON.parse(json);
      assert.equal(frames.length,451);
      let previous=count;
      for(const {p,id,shells} of frames){
        assert(p.length%4===0 && p.length/4<=previous);
        previous=p.length/4;
        let mass=0, max=0;
        for(let i=0;i<p.length;i+=4){
          assert(p[i+2]>0 && p[i+3]>0);
          mass+=p[i+2];
          max=Math.max(max,p[i+2]);
        }
        assert.equal(max,p[id*4+2]);
        assert.equal(mass,count);
        assert.equal(shells.reduce((a,b)=>a+b,0)+max,count);
      }
      const {p,id,shells}=frames.at(-1);
      const row={count,ticks,seed,spin,law,bodies:p.length/4,largest:p[id*4+2],shells};
      rows.push(row);
      if(seed===77) demos.push({law,spin,frames});
    }
  }
}
fs.writeFileSync('benchmarks/collapse.jsonl',rows.map(r=>JSON.stringify(r)).join('\n')+'\n');
{
  fs.writeFileSync('Collapse.html',fs.readFileSync('collapse-template.html','utf8')
    .replace('__DATA__',JSON.stringify(demos)));
}
console.table(rows.map(({seed,spin,law,bodies,largest})=>({seed,spin,law,bodies,largest})));
