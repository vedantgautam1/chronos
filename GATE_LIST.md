# Gate list

Decisions the director made alone (level 2, V2-D57), for the founder to read at each gate. Rewritten by a script from the decision log; newest first.

## Before G5

### B44: The look-ahead kit's spec now says the clean example strategy enters 26 times in the first 500 bars, not 12, and the test must check for exactly 26.

- When: 2026-12-30 18:40 UTC; validation
- Why: The spec's own price series gives 26 entries. That is still under the minimum of 30, so the expected result stays inconclusive and no pass mark moves. An exact count also catches errors that a check for fewer than 30 would miss.
- The alternatives: Send the build to review as it stands, with a test that only checks for fewer than 30 entries. That would leave a wrong figure in the spec and a looser test.
- How to undo it: Revert the one-line spec correction and the exact-count check in the test; the look-ahead tests themselves are not affected.
- State: not carried out yet, or its halt changed first
