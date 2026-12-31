```yaml
id: B30
title: "Criterion (c): several days unattended, across a Monday re-login"
size: S
model: sonnet
who: founder          # by hand: the founder's Mac or server, paper account and weekly login
needs: [B28, B29]
ticks: 2
touches:
  - v2/spike/src/chronos_spike/unattended.py            # new: the long run, its log, its start-up check
  - v2/spike/src/chronos_spike/unattended_report.py     # new: reads the log, gives the numbers
  - v2/spike/tests/test_unattended.py                   # new
  - v2/spike/run/com.chronos.spike.plist                # new: keeps it running on the Mac (or a systemd unit, by the founder's choice)
  - v2/spike/README.md                                  # the founder's steps: start, weekly login, stop
  - docs/v2/BUILD_NOTES.md
may_modify_tests: []
adds_dependencies: []
```

# B30 — Several days unattended

*Spike criterion (c) (master doc §9 step 3): "several days of sandbox paper on an IBKR paper account trading nano BTC futures, long and short, with no manual intervention", except the weekly login, whose cost is measured. Files touched: 6.*

*Amended 30 Dec 2026. The pass mark is unchanged. Fixed: how the background program gets the account number without it reaching this public repository, what happens while the Gateway is down, and what Nautilus does with a mismatch.*

## Why

Crypto trades around the clock, and IB Gateway doesn't stay logged in. This run shows what really happens at the nightly restart, the weekly login, the Friday pause and a dropped connection, before any money depends on it.

## Facts (checked 30 Dec)

- **Nightly:** the Gateway is built to restart daily, and "auto restart" does it without a login [Certain — read, IBKR's older API reference]. IBKR also warns that connections usually drop at least once a day for maintenance.
- **Weekly: the sources disagree on when.** The older reference says after "the nightly server reset on Saturday night". IBKR's current page says the weekly cycle starts on Monday [Likely — search result; BUILD_NOTES §5 has the same from 16 Nov]. IBC's guide says after 01:00 Eastern on Sunday. **So the run covers both Sunday and Monday and records when the login is really asked for.**
- **The exchange pauses** on Friday, 4 pm to 5 pm Central [Certain — read, the CFTC filing].
- **The adapter** (1.231.0) [Certain — read]: codes 1100 and 2110 count as connection lost, and 1101 and 1102 as restored. On reconnect it retries the same client id first. `reconciliation` at start-up is on by default. The two regular checks while running, `open_check_interval_secs` and `position_check_interval_secs`, are **off** by default.
- **`generate_missing_orders` is on by default:** when a check finds a difference, Nautilus makes up orders to match the broker [Certain — read, `live/config.py`]. The start-up comparison must therefore use a position read from IBKR before the node starts.
- **V2-D44:** a mismatch with the broker at start-up halts trading until the founder clears it. Nautilus by itself adopts what it finds.

## Steps that need the founder or an account

1. **[FOUNDER — decision]** The Mac or the server.
   - **Mac:** free. It must stay plugged in, open and online for 6 days.
   - **Server:** IB Gateway with a paper login would sit on the machine that holds the builders' tokens. That is a security decision (level 3b), and a separate server costs money.
   - **Recommendation: the Mac.**
2. **[FOUNDER — Mac]** Start it on a Thursday, following the README. Set the Gateway's auto-restart time, and keep B28's size limit.
3. **[FOUNDER — phone and Mac]** Do the weekly login when the Gateway asks, with the two-factor code, and write down the time. Touch nothing else.
4. **[FOUNDER — Mac]** Stop it on the Wednesday. Check that the account is flat. Run the report.
5. **[FOUNDER — account]** Download the statements for those days and run B27's `statement`.

## Read first

- B26 to B29, specs and reports. V2-D44, BUILD_NOTES §5 (the weekly login).
- Nautilus 1.231.0: `live/config.py` and the adapter's `client/connection.py`.

## Deliver

1. **`unattended.py`:** one node, through `ib_paper.py`, running B29's timed strategy on nano Bitcoin: long 1, flat, short 1, flat, one step every 2 hours.
   - The two regular checks are on (open orders every 60 seconds, positions every 60 seconds).
   - **At every start**, after `require_paper()` and before the node is built, it reads IBKR's position with the plain client and compares it with its saved one.
   - **While the Gateway is down**, the start-up check waits and tries again every 60 seconds, logging each try. It doesn't exit, and a Gateway that is down isn't a mismatch.
   - The saved position is written to a temporary file and renamed after each fill. A crash between a fill and the save shows up as a mismatch, so it halts.
   - A mismatch means it places no order, writes `HALTED` and why, and stays up. Only the founder clears it.
   - It writes a line every minute (time, connected or not, position, open orders, age of the last quote) and a line for every connection change, order, fill and check. No account number appears in the log.
   - With no quote for 60 seconds, or while disconnected, it sends nothing. A step missed that way is logged and not made up later.
2. **The plist:** starts it at login, restarts it if it stops, and keeps the Mac awake (`caffeinate -is`). A restart goes through the start-up check.
   - It is a **template**: no user name, folder or account number, because the repository is public. The README gives the one command that fills in the folder and installs it.
   - A program started this way doesn't see the Terminal's settings. So `TWS_ACCOUNT` is read from `~/.chronos-spike/account`, which the founder makes with mode 600. A missing file, or one others can read, is a refusal.
3. **`unattended_report.py`:** hours run; each outage with start, end and cause (nightly, weekly, Friday pause, other); minutes from the founder's login to the first good quote and to the first order; steps done, missed and why; whether a check after each reconnect found the position right; fills against IBKR's statement; and every manual action.
4. **README and BUILD_NOTES §5:** the weekly login as it really works, with its time.

## The pass mark, fixed now

Criterion (c) passes if all of these hold. It is not changed after the run starts:
- at least **120 hours**, from Thursday to at least Tuesday, covering one Friday pause, Sunday, and Monday;
- at least 8 long and 8 short round trips;
- no manual action except the weekly login;
- after every reconnect, position and open orders match IBKR's within 5 minutes, without help;
- never more than 1 contract, and never a duplicate order;
- every fill in the log is on the statement, and the other way round.

Time lost to the weekly login is **measured, not judged**. If the run fails, one more run is allowed after a fix, and both are reported.

## Steps

1. Tests (red) → the two programs (green), against a stand-in.
2. A 3-hour trial by the founder, including one Gateway restart by hand. It doesn't count.
3. **The run.** No session needs to be open, and it uses no Claude tokens.
4. The report program, report, CHANGELOG, status `needs_review`.

## Known answers and checks

- A stand-in that disconnects for 10 minutes: no orders in that time, the missed step logged, and the position checked before the next order.
- Stopped and started while holding 1 contract: it carries on with 1. Started with a different position at the broker: `HALTED`, no order.
- A made-up log with known outages gives exactly the known numbers. The same log with one unmatched fill fails the pass mark.
- The clock change and midnight UTC don't shift the timetable. A test over a fake week that includes the Friday pause gives the expected steps.
- The Gateway is down for 10 minutes at start-up: it waits, then carries on, with no `HALTED`.
- The plist template holds no `/Users/` path, no account number and no unfilled setting that would start it. An account file others can read: refused.
- No account number in any log or report.

**The spike's tests** run from `v2/spike/`, and no GitHub check runs them. As B23 says: v2's lint covers these files, and before the merge a session that didn't build this runs them on the Mac at the pull request's head commit and posts the commit, the command and the last line. No such comment, or any failure: no merge.

## Not in this build

Automatic weekly login: storing the password would be a security decision. Alerts to a phone. The watchdog. Profit or loss. Any live account.

## Halt if

- The account can't be made flat, or an order appears that the log didn't send. The founder closes it by hand first.
- The second run also fails the pass mark. That is the criterion's answer, and G3 decides on it.
- The founder can't be there for the weekly login in the chosen week: move the start by a week.

## For the gate

The report against the pass mark, line by line. The real cost of the weekly login, in minutes. Every outage.
