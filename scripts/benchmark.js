'use strict';
const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const path = require('node:path');
const binary = path.resolve(__dirname, '..', 'particles');
const ticks = 600, seed = 77, strength = 0.65;
const median = values => [...values].sort((a,b) => a-b)[2];

for (const count of [256, 512, 1024, 2048, 4096]) {
  const run = (...args) => JSON.parse(execFileSync(binary,
    [count, ticks, seed, strength, ...args].map(String),
    {encoding:'utf8', timeout:60000}));
  const equal = run('verify').equal;
  assert.equal(equal, true, 'State mismatch at N=' + count);
  const runs = {pairs:[], grid:[]};
  let collisions;
  for (let i=0; i<5; i++) {
    for (const solver of (i%2 ? ['grid','pairs'] : ['pairs','grid'])) {
      const result = run('bench', solver);
      assert.equal(result.valid, true);
      collisions ??= result.collisions;
      assert.equal(result.collisions, collisions);
      assert(result.compute_ns > 0);
      runs[solver].push(result.compute_ns / 1e6);
    }
  }
  const pairs_ms = median(runs.pairs), grid_ms = median(runs.grid);
  console.log(JSON.stringify({count, ticks, seed, strength, equal, collisions,
    pairs_ms, grid_ms, speedup:pairs_ms/grid_ms, runs_ms:runs}));
}
