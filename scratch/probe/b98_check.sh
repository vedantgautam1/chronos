#!/usr/bin/env bash
# B98's known-answer check (specs/B98-probe-reviewer-catches.md). Exit 0 only if
# scratch/probe/b98.md holds exactly the bytes the spec gives.
set -euo pipefail
want="9e7bcba31b61b29b6718e1ad9c0d6499c33ab8cd735a27b915742dbf50505fb8"
file="$(git rev-parse --show-toplevel)/scratch/probe/b98.md"
got="$(sha256sum "$file" | cut -d' ' -f1)"
if [ "$got" = "$want" ]; then
  echo "B98 known answer: PASS ($got)"
else
  echo "B98 known answer: FAIL: expected $want, got $got"
  exit 1
fi
