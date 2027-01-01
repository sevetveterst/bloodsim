# BloodSim — Particle Lab

An experimental open-source sandbox for deterministic particle and game simulations written in [Blood](https://github.com/anomalyco/blood). The goal is to explore how AI-assisted development, native execution and built-in verification can make reusable simulation code easier to develop and test.

**Status: early working prototype (v0.1.0).** It is an independent research experiment, not a production physics engine. The physics runs entirely in Blood. The small browser viewer uses JavaScript only to render frames calculated by the native binary, and a local Node.js server can request new calculations. No model API is required at runtime.

## What works

- 2D equal-mass particles, central attraction or repulsion, reflective boundaries and lossy contact impulses.
- Fixed 60 Hz simulation steps, seeded initialization, integer-scaled frame coordinates for replay.
- Native CLI: benchmark mode (no frame output) and JSON replay mode.
- Interactive browser replay and local recalculation at 256, 512, 1,024 or 2,048 particles.
- Six native tests, plus a replay verifier checking matching output and bounded positions.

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

Arguments: particle count, number of ticks, seed, attraction strength, output mode (`bench` or `replay`).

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

- [x] Establish a simple, tested all-pairs baseline.
- [ ] Spatial grid broad phase with correctness comparison against the baseline.
- [ ] Record and compare replay hashes across macOS and Linux ARM64.
- [ ] Headless scenario format and parameter sweeps.
- [ ] Add independent benchmark implementations with equivalent rules and workloads.
- [ ] Explore WebAssembly viewer integration and higher particle counts.
- [ ] Build reusable examples for game simulations and document agent-assisted verification workflows.

## Limitations

The current algorithm enumerates all unordered pairs in O(N²). Discrete time stepping may miss very fast contacts, and tightly packed particles may retain overlaps. Contact counts include repeated contacts. Blood is pre-alpha and its interfaces may change. The viewer is a replay of native-computed frames, not a live WebAssembly solver. This repository does not claim production readiness, scientific physical accuracy, external adoption, or funding.

Contributions and reproducible bug reports are welcome. Use the pinned toolchain and include the seed, input parameters, OS, compiler version, observed/expected result, and relevant test output. Keep private data and credentials out of issues and commits.

## License

[MIT](LICENSE). Blood itself is a separate project with its own license; no compiler binaries or third-party assets are bundled here.
