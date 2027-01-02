# BloodSim — scientific simulations in Blood

[Русская версия](README.ru.md) · [Research data](benchmarks) · [MIT](LICENSE)

**Our goal is to build a next-generation environment for scientific simulations that run on modest hardware.** We want researchers and AI agents to be able to define an experiment, run it locally, check the physics and reproduce the result. We measure compute time and peak memory alongside numerical error and conservation laws.

BloodSim is an early research prototype built with [Blood](https://github.com/anomalyco/blood). The current CLI and browser replays run without an AI service. We plan to let agents submit parameter sweeps and inspect structured results. Local AI models could then suggest follow-up experiments and flag anomalous runs, with model versions, inputs and decisions recorded for reproducibility. Built-in model inference is planned.

## From a uniform cloud to a cosmic web

![Three views of the same simulated volume at steps 0, 64 and 80](docs/evolution.jpg)

The 16-million-particle run at steps **0, 64 and 80**, viewed from a moving camera. Each frame shows the same one million sampled particles. From step 64 to 80, the densest 1% of cells held **52.37% → 64.46%** of total mass. Cells below one fifth of the mean density occupied **62.12% → 69.81%** of the volume. These measurements use all particles on a 100³ comoving grid. [3D measurements](benchmarks/future16.json) · [Rebuild the animation](docs/program.md#replay)

### How far did we scale?

Apple M5 Pro, 48 GiB, CPU only, Blood 0.0.30. Each row links to measurements for one 64-step run with seed 20261001, a 50 Mpc periodic cube, 64 sectors and a fixed 256³ force mesh.

| Million particles | Evolution (s) | Mean CPU cores | Peak RSS (GiB) |
|---:|---:|---:|---:|
| [1](benchmarks/scale.json) | 40.59 | 6.86 | 1.48 |
| [4](benchmarks/scale.json) | 162.44 | 12.33 | 2.00 |
| [8](benchmarks/scale-large.json) | 344.63 | 14.52 | 2.98 |
| [16](benchmarks/scale-large.json) | 840.48 | 15.35 | 4.02 |
| [32](benchmarks/scale-32m.json) | 1717.30 | 15.52 | 8.93 |
| [64](benchmarks/scale-64m.json) | 4125.41 | 15.66 | 14.64 |

At 64 million particles all sector mass checks passed. Doubling from 32 to 64 million increased evolution time by 2.40×. The final projected mass distributions differed by 3.59% in total variation on a 400 × 400 grid. Particle sampling also changed. This measures sensitivity to resolution, not absolute accuracy. CPU and RSS cover the entire process, including setup. [Methods and limitations (RU)](experiments/cosmos/SCALING.ru.md)

In the [Rust comparison](benchmarks/scale.json), all 18 maps matched byte for byte. At four million particles Rust took 150.79 s and Blood 162.44 s. Both used the same starting states and force tables. Single runs with different threading strategies cannot establish a language ranking.

### Where to start

| Goal | Entry point |
|---|---|
| Run a small interactive experiment | [2D quick start](#getting-started) · [local server](server.js) |
| Reproduce 3D gravity | [Blood package](experiments/cosmos) · [build and run](docs/program.md#replay) |
| Inspect experiments | [Measurements](benchmarks) · [legacy hybrid comparison](experiments/t66) |
| Follow development | [Configurable simulation program](docs/program.md) |

The next milestone is a local program that lets a researcher choose a model, edit parameters, estimate resource use, run the solver and compare saved results. Today the 2D demo exposes limited controls and the 3D solver uses named presets.

## Other research results on Apple M5 Pro

| Experiment | Observation | Scope |
|---|---|---|
| [Collision grid](benchmarks/grid-m5-pro.jsonl) | 2.81–3.58× faster than all pairs in Blood | Matching positions, velocities and contact counts at each step for five tested sizes |
| [Cloud collapse](COLLAPSE.ru.md) | With compression, median largest mass fell from 507 to 65 out of 512 between zero and fastest rotation | 24 runs across three seeds and two compression rules |
| [Blood and NumPy](SECTOR.ru.md) | At 16,384 particles without merging, 59.07 vs 169.22 ms for 240 steps | With merging at that size, the coarse mesh differed from direct gravity by 57.38% in radial mass distribution |
| [Standalone T-66 in Blood](experiments/cosmos/README.md) | 203.80 s vs 1000.70 s in an earlier C++ run. All 67 files matched byte for byte | Up to 825,490 particles. Higher average CPU utilization, lower peak RSS. Parallelism and memory layout differ. [Measurements](benchmarks/cosmos.json) |
| [Hybrid T-66](experiments/t66/README.md) | All 66 density maps and the final summary matched byte for byte | Up to 825,490 particles. Blood replaced the octree walk in a C++ solver. The walk took 173.28 s vs 168.59 s in C++ in one paired run |

Only the hybrid T-66 experiment needs a separate legacy checkout and reference files. Its [full logs](benchmarks/t66-full.txt) include both the traversal and end-to-end times. These measurements do not establish a general performance ranking.

## 2D capabilities

- 2D equal-mass particles, central attraction or repulsion, reflective boundaries and lossy contact impulses.
- Fixed 60 Hz simulation steps, seeded initialization, integer-scaled frame coordinates for replay.
- Native CLI with benchmark, equivalence check and JSON replay modes.
- Interactive browser replay and local recalculation at 256, 512, 1,024 or 2,048 particles.
- Twelve native tests in the main package, plus a replay verifier checking matching output and bounded positions.

## Getting started

Requirements: Blood **v0.0.30**, a compatible Clang toolchain, Node.js for the optional viewer and verification scripts. The first implementation was tested on Apple Silicon with Apple Clang 21. Linux ARM64 support is an upstream capability but this project has not yet been validated there.

Install the pinned compiler using its [official release](https://github.com/anomalyco/blood/releases/tag/v0.0.30) and add it to your PATH. Then:

```sh
git clone https://github.com/sevetveterst/bloodsim.git
cd bloodsim
sh scripts/build.sh
node scripts/verify-replay.js
```

Open the generated `BloodSim.html` file to watch an offline replay. To enable parameter controls and recalculate with the native engine, run `node server.js` and open <http://127.0.0.1:18783/>. Press Ctrl+C to stop the server. It is local-only, not a production web service.

The CLI can also be used independently:

```sh
./particles 2048 600 77 0.65 bench
./particles 512 600 77 0.65 replay > replay.json
node scripts/benchmark.js
```

Arguments are particle count, ticks, seed, attraction strength, output mode and optional solver. Both `bench` and `replay` use `grid` from 256 particles up and `pairs` below that. This conservative threshold is the smallest benchmark size. The `verify` mode always runs both solvers and reports JSON equality. Check the returned boolean or run the benchmark script for automated failure detection.

```sh
./particles 2048 600 77 0.65 bench pairs
./particles 2048 600 77 0.65 bench grid
./particles 2048 600 77 0.65 verify
```

## Ordered grid experiment

The 960 × 540 domain uses 80 × 45 cells of side 12. After integration each particle belongs to one linked list. For each index i we remove i and search the cells intersecting its center ± one diameter along both axes. Any overlap must be in this rectangle. We select the lowest overlapping index j still eligible, apply the original impulse and correction, relocate j if needed, then search again around the new center of i for indices above j. Skipped pairs would have had no effect. This preserves the sequential order even for contact chains. Edge cells also hold temporarily out-of-bounds centers until the original final reflection pass.

Apple M5 Pro, macOS 27.2.1, Blood 0.0.30 (#76630ce8), Apple Clang 21.0.0, Node 26.8.1. Run `sh scripts/build.sh`, `node scripts/verify-replay.js` and `node scripts/benchmark.js`. Each size starts with a separate full-state check. Five runs per solver alternate which solver goes first, starting with pairs. Times are medians of internal compute times in milliseconds for 600 ticks, seed 77, strength 0.65. They include grid allocation and rebuilding each tick, excluding startup, initialization, verification, rendering and JSON output. Speedup divides the two medians. [Raw runs in execution order per solver](benchmarks/grid-m5-pro.jsonl).

| Particles | Pairs (ms) | Grid (ms) | Speedup | Contacts |
| ---: | ---: | ---: | ---: | ---: |
| 256 | 8.44 | 2.88 | 2.93× | 6344 |
| 512 | 30.83 | 8.60 | 3.58× | 30630 |
| 1024 | 120.51 | 34.89 | 3.45× | 253829 |
| 2048 | 480.32 | 170.91 | 2.81× | 1568964 |
| 4096 | 1890.52 | 653.28 | 2.89× | 5435447 |

All eight native tests passed and lint reported zero findings. At all five sizes, every tick matched in contact count and numeric f64 values of x, y, vx and vy. An additional 27 checks passed for the Cartesian product of counts 64/257/1000, seeds 0/1/123456 and strengths −2/0/2 over 360 ticks. Default replay JSON matched a separate build of commit `1036fb7` at all five sizes plus 255 for the benchmark parameters, excluding only compute_ns. These checks cover selected inputs on one machine. They do not prove general equivalence or a universal speedup.

## First benchmark — January 1, 2027

Apple Silicon Mac, Blood 0.0.30 release build, Apple Clang 21. Fixed 600 steps, seed 77, strength 0.65. Median of five measured runs, using the native engine's internal compute timer; excludes rendering and JSON output. All runs returned valid final state. The original measurements are in [benchmarks/apple-silicon-2027-01-01.jsonl](benchmarks/apple-silicon-2027-01-01.jsonl).

| Particles | Median compute time | Contact events |
| ---: | ---: | ---: |
| 256 | 8.67 ms | 6,344 |
| 512 | 31.81 ms | 30,630 |
| 1,024 | 122.55 ms | 253,829 |
| 2,048 | 491.05 ms | 1,568,964 |

Repeated trials on the same machine and compiler produced identical quantized coordinates for the same seed. These are preliminary measurements, not comparisons with C++, Rust, Python or C#. They do not establish cross-platform determinism or superiority to another language. Reproduce independently before drawing conclusions.

## Research roadmap

- [ ] Define a versioned scenario format and record CPU, memory and accuracy budgets.
- [ ] Add an agent interface for repeatable experiments and optional local model inference.

- [x] Establish a simple, tested all-pairs baseline.
- [x] Spatial grid broad phase with correctness comparison against the baseline.
- [ ] Record and compare replay hashes across macOS and Linux ARM64.
- [ ] Automate parameter sweeps with reference checks.
- [x] Compare fixed 3D workloads against an independent Rust implementation.
- [ ] Explore WebAssembly viewer integration and higher particle counts.
- [ ] Build reusable examples for game simulations and document agent-assisted verification workflows.

## Limitations

The reference solver enumerates all unordered pairs in O(N²). The grid can be slower in crowded cells because each contact triggers a new search and list removal can be linear. The original collision modes accept up to 4,096 particles. The 2D sector mesh accepts up to 32,768. Discrete time stepping may miss very fast contacts, and tightly packed particles may retain overlaps. Contact counts include repeated contacts. Blood is pre-alpha and its interfaces may change. The viewer is a replay of native-computed frames, not a live WebAssembly solver. This repository does not claim production readiness, scientific physical accuracy, external adoption, or funding.

Contributions and reproducible bug reports are welcome. Use the pinned toolchain and include the seed, input parameters, OS, compiler version, observed/expected result, and relevant test output. Keep private data and credentials out of issues and commits.

## Cloud collapse experiment

After building, run `node scripts/collapse.js` and open `Collapse.html`. Compare eight seeded replays or inspect [24 runs](benchmarks/collapse.jsonl). Example: `./particles 512 1800 77 0.025 collapse compact`. The fourth argument is angular velocity. Choose `compact` for prescribed compression or `flat` for constant surface density. Bound overlapping bodies merge under softened planar gravity. This model omits gas pressure, internal spin and thermal evolution. Rings measure surrounding mass, not stellar interiors. [Method and limitations in Russian](COLLAPSE.ru.md).

## License

[MIT](LICENSE). Blood and external research dependencies retain their own licenses.
