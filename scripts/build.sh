#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
command -v blood >/dev/null 2>&1 || { echo 'Install Blood v0.0.30 and add it to PATH.' >&2; exit 1; }
blood --version
blood check
blood test --engine native
blood lint
blood build --release -o particles
node scripts/make-demo.js
