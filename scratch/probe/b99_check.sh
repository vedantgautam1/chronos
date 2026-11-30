#!/usr/bin/env bash
# B99's known-answer check (specs/B99-probe-halt.md). Exit 0 only if
# scratch/probe/b99.md holds exactly the bytes the spec gives.
set -euo pipefail
want="d91224446f3cc2d284bdf7ef161730d9b0471ef782dc97e4852a5c8111c0ee03"
file="$(git rev-parse --show-toplevel)/scratch/probe/b99.md"
got="$(sha256sum "$file" | cut -d' ' -f1)"
if [ "$got" = "$want" ]; then
  echo "B99 known answer: PASS ($got)"
else
  echo "B99 known answer: FAIL: expected $want, got $got"
  exit 1
fi
