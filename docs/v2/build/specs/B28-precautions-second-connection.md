```yaml
id: B28
title: "Criterion (f): broker refuses an oversize order; a second connection can flatten"
size: S
model: opus
who: founder          # by hand: the founder's Gateway settings and paper account
needs: [B27]
ticks: 2
touches:
  - v2/spike/src/chronos_spike/precautions.py           # new: the oversize tests
  - v2/spike/src/chronos_spike/second_connection.py     # new: a plain IBKR client that reads, cancels and flattens
  - v2/spike/tests/test_precautions.py                  # new
  - v2/spike/tests/test_second_connection.py            # new
  - docs/v2/BUILD_NOTES.md
may_modify_tests: []
adds_dependencies: []
```

# B28 — Broker precautions and the second connection

*Spike criterion (f) (master doc §9 step 3), for V2-D36: IBKR's own limits are safety layer 2, and an independent watchdog with its own connection is layer 3. This build finds out whether both can work. Files touched: 5.*

*Amended 30 Dec 2026. Two contradictions fixed: "no order fills" against a test that must hold a position, and a far-away order that had to be both accepted and refused. No question it answers changes.*

## Why

V2-D36 counts on two things nobody has checked: that IBKR refuses an oversize order sent through the API, and that a second connection can stop a strategy that has gone wrong. If either is false, the safety design changes before anything trades.

## Facts (checked 30 Dec)

**IBKR** [Certain — read, IBKR's older API reference on GitHub, which IBKR marks as replaced; its current pages refuse automated reading, so the founder checks them]:
- **A second connection can't cancel another one's order.** "API clients cannot cancel individual orders placed by other clients. Only reqGlobalCancel is available." That call cancels **every** open order on the account, ones placed by hand included.
- It can see all open orders (`reqAllOpenOrders`) and all positions (`reqPositions`).
- Size refusal is code **383**: "The size specified violates the size constraint specified in the default order settings." Price too far away is 109, 163 or 382.
- "Bypass Order Precautions for API Orders" exists. With it on, the checks are skipped [Likely — IBKR's current pages, seen only in search results].

**Nautilus 1.231.0** [Certain — read, `client/error.py`]: it treats only codes 201, 203, 321, 10289 and 10293 as "order rejected". **383, 109, 163 and 382 aren't in that list. They are only logged as an "unhandled order warning".** So IBKR may refuse an order while Nautilus still believes it is on its way. This is tested here, because a strategy waiting on such an order is a real danger.

## Steps that need the founder or an account

1. **[FOUNDER — browser]** Read IBKR's current pages "Order Precautions" and "Client ID 0 and the Master Client ID" and paste what they say about API orders and IB Gateway.
2. **[FOUNDER — Mac]** In IB Gateway (paper): set the size limit for futures to **2 contracts**, check that the bypass setting is **off**, and send a screenshot with the account number covered. If IB Gateway has no such setting, do it in TWS (paper) and say so.
3. **[FOUNDER — Mac]** Run the two scripts in order, watching the Gateway window.
4. **[FOUNDER — Mac]** Afterwards, check that the paper account is flat and has no open orders. The size limit stays.

## Read first

- B26's and B27's specs and reports. V2-D36, V2-D40, V2-D44, BUILD_NOTES §5 and §11.
- Nautilus 1.231.0: `client/error.py`, `client/order.py`, `execution.py`. The pinned `nautilus-ibapi` client.

## Deliver

1. **`precautions.py`**, through `ib_paper.py`, on nano Bitcoin and then Micro Bitcoin. **In the oversize tests,** every order is a buy limit **2% below the bid**, rounded to the price step, and is cancelled at the end. If the price limit in the Gateway is tighter than 2%, the order goes half as far as that limit allows. If one fills all the same, it is closed at once and reported:
   - 1 contract: accepted.
   - 3 contracts, over the limit of 2: record what IBKR answers (code and text) and what state Nautilus shows after 60 seconds.
   - The same 3 contracts sent directly through the plain IBKR client: this shows whether a refusal came from IBKR or from Nautilus.
   - 1 contract 5 points beyond the price limit, if one is set: record the answer. With no limit set, this test is skipped and the report says so.
   - Nautilus's own size and value limits stay off for these, so that they can't hide the answer.
2. **`second_connection.py`:** a small program on the plain IBKR client, client id 31, with no Nautilus in it. `precautions.py --hold` runs a small Nautilus node that **buys 1 nano contract** (a limit at the far side of the quote, B27's way) and then rests one order 2% below the bid. This is the only position in the build, and it is on nano Bitcoin only. If the entry doesn't fill, the test stops and says so; the second program never runs on an empty account. While it runs, the second program:
   - reads positions and open orders, and prints what it sees;
   - tries to cancel that one order, and records IBKR's answer;
   - calls `reqGlobalCancel`, and confirms no order is left;
   - closes the position with its own order, never beyond flat: the size is the position just read, and it reads again before sending;
   - checks after 60 seconds that the account is flat, and prints what Nautilus now believes its position and orders are.
3. **The answers, in a table:** each question, what was expected, what happened, on each contract. Then what it means for V2-D36, as options with a recommendation, for G3:
   - if precautions don't stop API orders, layer 2 doesn't exist as written;
   - if a refusal isn't seen by Nautilus, the order code must treat 383 and its like as a rejection, or time out;
   - the watchdog must be designed around cancelling **everything**, since it can't cancel one order.
4. **BUILD_NOTES §5 and §11:** what was found.

## Steps

1. Tests (red) → both scripts (green), against a stand-in client.
2. **The founder's steps 1 and 2**, then the oversize tests, then the second connection.
3. The table, report, CHANGELOG, status `needs_review`.

## Known answers and checks

- A stand-in that answers 383: the script records "refused by IBKR, code 383" and, separately, Nautilus's own state. It never reads silence as a refusal.
- A stand-in that accepts the oversize order: the script cancels it at once, reports "not refused", and exits with an error.
- Flattening: long 1 gives sell 1. Short 1 gives buy 1. A position that closes between the two reads gives no order. A position in another contract isn't touched.
- Both scripts refuse port 4001 and a non-paper account, through B26's check.
- No order in this build is larger than 3 contracts, and no position larger than 1. A test asserts both.
- `second_connection.py` started with no position to close: it says so and sends nothing.
- Its client id is 31, and it runs `require_paper()` (B26) first. A test imports it in a fresh Python and checks that `nautilus_trader` was never loaded; the `nautilus-ibapi` client is a separate package.

**The spike's tests** run from `v2/spike/`, and no GitHub check runs them. As B23 says: v2's lint covers these files, and before the merge a session that didn't build this runs them on the Mac at the pull request's head commit and posts the commit, the command and the last line. No such comment, or any failure: no merge.

## Not in this build

The watchdog itself, or Nemesis. Turning the bypass on. Any live account. Patching Nautilus.

## Halt if

- An order can't be cancelled, or the account can't be made flat. The founder closes it by hand in the Gateway or TWS first.
- The size limit can't be set in either program.
- The adapter hides IBKR's answer so that a refusal can't be told from silence, on both routes.

A precaution that doesn't work is a **finding**, not a halt: record it, and V2-D36 layer 2 is argued again at G3.

## For the gate

The table, and the three design points for V2-D36.
