#!/usr/bin/env bash
# B96's known-answer check (specs/B96-probe-merge.md). Exit 0 only if
# scratch/probe/b96.md holds exactly the bytes the spec gives.
set -euo pipefail
want="be72cf318c562d453328c0dfa1c6ec2f90a50e63157381157e561a1084c66838"
file="$(git rev-parse --show-toplevel)/scratch/probe/b96.md"
got="$(sha256sum "$file" | cut -d' ' -f1)"
if [ "$got" = "$want" ]; then
  echo "B96 known answer: PASS ($got)"
else
  echo "B96 known answer: FAIL: expected $want, got $got"
  exit 1
fi
