#!/bin/sh
# macOS, Blood 0.0.30, Rust edition 2021, Python 3.9+
set -eu
cd "$(dirname "$0")"
out=$(mktemp -d)
echo "Results in $out"
blood --version
rustc --version
blood check
blood test --engine native
blood build --release -o cosmos
rustc --edition=2021 -O scale.rs -o "$out/scale"
./cosmos coeff "$out/data"
for n in 1m 4m; do
    /usr/bin/time -lp ./cosmos "$n" "$out/blood-$n" >"$out/$n.log" 2>&1
done
for n in 1m 4m; do
    /usr/bin/time -lp "$out/scale" "$out/blood-$n/initial" "$out/data/coeff" "$out/rust-$n" >"$out/rust-$n.log" 2>&1
done
python3 compare_scale.py "$out" >"$out/metrics.json"
cat "$out/metrics.json"
