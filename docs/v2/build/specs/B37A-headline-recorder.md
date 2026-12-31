```yaml
id: B37A
title: "Headline recorder on the VPS: a short list of RSS feeds, each headline stored with the time we first saw it, its own user, no GitHub token (V2-D61)"
size: M
model: opus
who: founder          # by hand (V2-D61): it runs on the server that holds the builders' tokens
needs: [B04C]         # V2-D61's order
ticks: 3
touches:
  - v2/tools/collect/headline_recorder.py               # new: one file, standard library only
  - v2/config/collect/headline_feeds.json               # new: the feeds, their terms, on or off
  - v2/tools/collect/vps/chronos-headlines.service      # new
  - v2/tools/collect/vps/chronos-headlines.timer        # new
  - v2/tools/collect/vps/install.sh                     # new: run by the founder with sudo
  - docs/v2/build/HANDBOOK.md                           # "Headline recorder on the VPS": install, check, copy, stop
  - v2/tests/tools/collect/test_headline_recorder.py    # new
  - v2/tests/tools/collect/test_headline_units.py       # new: the unit files and install.sh, read as text
  - v2/tests/tools/collect/fixtures/feeds/*.xml         # new: small made-up feeds, no real headlines
may_modify_tests: []
adds_dependencies: []
```

# B37A — The headline recorder

*V2-D61 (27 Dec): the headline recorder starts after G2, on the VPS already rented, under its own user, with no access to any GitHub token. GDELT, Kraken trades and the other collectors stay where V2-D30 puts them. Files touched: 8, plus at most 6 fixture files: 14 is the cap for M, and fixtures count. Other feeds a test needs are built in the test.*

*Amended 30 Dec 2026, after reading this spec against the real server files and the code. All fixes are equally strict or stricter. The one that matters most: the installer no longer runs git as root in the builders' folder.*

## Why

**Headlines as they looked at the time can't be collected later** (master doc §1). S-NEWS is forward-only, so its evidence starts the day the recorder does.

**The server is shared with Codex's builder** [Certain — read, HANDBOOK §2A]. `chronos-runner` holds a push token under `/var/lib/chronos-codex`. The recorder reads text from strangers every few minutes, so it must not be able to reach that folder, `chronos-agent`'s sign-in, or anything else of theirs.

**Some publishers' terms forbid this** [Certain — read, 30 Dec]. This is new, and it decides which feeds can be on:

| Publisher | What its terms say |
|---|---|
| SEC | Scripted access is allowed, at most 10 requests a second, with a declared user agent. Content is free to reuse |
| Federal Reserve | The site's content is in the public domain |
| CoinDesk | No "robot, spider, scraper, or other automated means" without written permission |
| Cointelegraph | "Automated scraping" prohibited without written permission. So is use in operating AI systems |
| The Block | Its RSS feed may be used only in "an RSS feed reader", with no systematic data collection |
| Decrypt | Not read: the page gave 404 |

So the recorder starts with official feeds. Each press feed is the founder's decision, and is off until then.

**The feeds work** [Certain — run, 30 Dec, one fetch each]. All of these answered 200 with valid XML: `sec.gov/news/pressreleases.rss` (25 items), `federalreserve.gov/feeds/press_all.xml` (20), `cftc.gov/RSS/RSSGP/rssgp.xml` (10), `ecb.europa.eu/rss/press.html` (15), `status.kraken.com/history.rss` (25), `status.coinbase.com/history.rss` (25). Every item has a `guid`. Two things to handle:
- The two status feeds carry dates in the future, because they list planned maintenance.
- A busy press feed can hold only 8 to 12 hours of items, so a long outage loses some for good.

## Read first

- Master doc V2-D61, V2-D30, V2-D46; `docs/v2/specs/sentiment-strategy.md` "Pipeline" step 1; the B34 and B37 cards; BUILD_NOTES §7.
- HANDBOOK §2A (the users and folders already on the server) and `v2/tools/loop/vps/`.
- Each feed's terms page, fresh, before it is set to on.

## Deliver

1. **`headline_recorder.py`**, one file, standard library only, run with `python3 -I`. It must run on the server's own Python (3.12 on Ubuntu 24.04 [Likely]) as well as the repository's 3.14. One run polls every enabled feed that is due, then exits.
   - **Fetch.** `https` only. The address rule is one pure function, tested with plain strings. The network tests run against a local plain-`http` server, through a private argument that only tests pass; a test scans the file to show that nothing else passes it. It asks for uncompressed replies, and the 5 MB limit counts bytes as they arrive. A redirect is followed only to the same host, or to one listed for that feed. 20-second timeout, 5 MB limit, `If-None-Match` and `If-Modified-Since` when the feed gives them. The least gap between polls of one feed is 5 minutes; a 429 or a 5xx doubles it, up to 2 hours. **Time is counted in 5-minute slots** (`floor(unix time / 300)`), and a feed is due when enough slots have passed. A timer is never exact: counting seconds, a run 4 min 59 s after the last would skip every feed, and polls would come every 10 minutes. A 304 is a good poll. It never opens an article's link.
   - **Parse.** RSS and Atom. A document with a `DOCTYPE` or an `ENTITY` is refused, **by the parser reporting one** (expat's declaration handlers), never by searching the bytes. A search refuses honest feeds that quote HTML, and misses a declaration in UTF-16 [Certain — run, 30 Dec]. Text is stored as data: never run, never put in a shell command, never used as a file name.
   - **The user agent** comes from `/etc/chronos-headlines/user-agent`, not from the repository. The SEC asks for a contact, the repository is public, and the founder chooses what to put there. With no such file, feeds marked `needs_contact` are skipped and say so.
2. **What is stored,** under `/var/lib/chronos-headlines/`:
   - `raw/<date>/<sha256>.xml.gz`: the response exactly as received, written before anything is parsed, never changed, once per distinct content.
   - `items/<date>.jsonl`: one line per new item, append-only: `first_seen_utc`, `source`, `source_type`, `guid`, `url`, `headline`, `text_hash`, `published_raw`, `raw_sha256`, `flags`.
   - `runs/<date>.jsonl`: one line per feed per poll: start, end, status, items seen, items new, error. Gap lines go here too.
   - `state.json`: what has been seen, and each feed's ETag. It is written to a temporary file and renamed. If it is lost, it is rebuilt from `items/`.
   - `pending.json`: written and synced after the raw file and before the item lines (feed, raw file, time received), and removed once the run line is written. The next run finishes a pending poll first, **with the time received then**, not its own. A half-written last line is cut back to the last whole one.
   - **An item's identity** is its `guid` (Atom's `id`); without one, its link; without that, the hash of its headline and date text. `revised` needs the same `guid` or link.
3. **Times that can be trusted.**
   - `first_seen_utc` is our clock when the response had fully arrived, in UTC. It is the value to use as `available_at`. `published_raw` is the publisher's own text and is never used for timing.
   - **Items already there on a feed's first poll** are flagged `backlog`: we don't know when they appeared.
   - **After a gap** (no good poll for three intervals), a gap line is written with its start and end, and new items are flagged `after_gap`. If the feed no longer shows any item we had seen, the gap line says `possible_loss`.
   - A headline changed under the same `guid` is a new line flagged `revised`. The old line stays.
   - The same story in two feeds is two lines. Grouping them is later work (B37's card).
   - A run refuses to start if the clock isn't synchronised: on the server, unless `timedatectl show -p NTPSynchronized --value` prints `yes`. On the Mac, only `--trial` skips this, and it refuses to write under `/var/lib`.
4. **`headline_feeds.json`.** Per feed: name, URL, `source_type`, interval, allowed redirect hosts, `needs_contact`, `enabled`, and `terms` (the page, the date read, the sentence that allows it). The recorder refuses to poll a feed that is enabled without `terms`. On at the start: SEC and the Federal Reserve, plus CFTC, ECB, Kraken status and Coinbase status if the builder finds terms that allow it. The four press feeds are listed and off.
5. **Its own user, and nothing shared.** `install.sh`, run by the founder with `sudo`, which prints each thing it does and can be run twice safely:
   - It creates `chronos-headlines`, a system user with no login, no `sudo` rule, and no membership of `chronos-codex` or any other group.
   - It copies the recorder and the feed list from a commit the founder names to `/opt/chronos-headlines/`, owned by root, so the recorder can't change its own code.
   - **Never from the runner's clone.** A repository's own settings can make git run a program, `git status` included [Certain — run, 30 Dec]. Root running git in a folder the builders' users can write to would hand them the server. It doesn't read any file there either.
   - Instead it fetches the commit from the public address over `https`, with no credential, into a new empty folder, **as `chronos-headlines`, not root** [the fetch itself: Certain — run, 30 Dec, on the Mac]. The founder gives the full 40-character commit; anything shorter is refused. Root then copies out only the files it needs, refusing a symbolic link.
   - `install.sh` itself is downloaded the same way and read before it is run. HANDBOOK gives the commands.
   - It installs the unit and timer but doesn't turn the timer on.
6. **The unit.** `User=chronos-headlines`, `Type=oneshot`, a 5-minute timer, never two at once. `ProtectSystem=strict`, `ProtectHome=yes`, `StateDirectory=chronos-headlines`, `InaccessiblePaths=` for `/var/lib/chronos-codex`, `/var/lib/chronos-tester` and `/var/lib/chronos-status-export`, each with a leading `-` so that a folder missing from the server doesn't stop the unit from starting, `AccuracySec=1s` in the timer, `NoNewPrivileges`, `PrivateTmp`, `PrivateDevices`, an empty `CapabilityBoundingSet`, `SystemCallFilter=@system-service`, `MemoryMax=256M`, `CPUQuota=20%`, `Nice=10`. The builder's work always comes first.
7. **Disk.** Above 80% full, the recorder stops writing raw files, keeps writing items, and says so in the run line. Above 90% it stops. It never deletes anything.
8. **`headline_recorder.py --status`:** one screen in plain words. Per feed: last good poll, items today, gaps in the last week; then disk used. It exits 1 if any enabled feed has had no good poll for an hour. This is the whole alert for now: B34 builds alerts that reach a phone.
9. **HANDBOOK:** the founder's steps below, word for word as commands, and how to stop it.

## Steps that need the founder

Everything on the server is done by the founder; the build session only writes and tests the files.

1. **[FOUNDER — decision]** Which press feeds may be on, if any (the pull request's question 1).
2. **[FOUNDER — server]** Check the Ubuntu and Python versions and the free disk space, and paste them.
3. **[FOUNDER — server]** Write the contact line for the SEC in `/etc/chronos-headlines/user-agent`. It isn't pasted into any chat or committed.
4. **[FOUNDER — server]** After the merge, run `install.sh`, then `systemd-analyze verify` on the two units, then the separation check, then one run by hand. The separation check runs **both** as the plain user and inside the unit's own limits (`systemd-run` with the same settings), because the unit's limits could hide a folder that is really open.
5. **[FOUNDER — server]** Turn the timer on. Look at `--status` after an hour and after a day.
6. **[FOUNDER — Mac]** Once a week, copy the folder to the Mac with the `rsync` command given. Until B32's backups exist, this is the only second copy.

No new account, no payment, no key.

## Steps

1. The fixtures and tests for parsing, first-seen and the flags (red) → green.
2. Tests for fetching against a local test server: redirects, size, timeout, 304, back-off (red) → green.
3. Storage, crash safety, `--status`. Then the unit, the timer, `install.sh` and their tests.
4. A half-hour run on the Mac against the enabled feeds, into a temporary folder. Its counts go in the report, not its headlines.
5. HANDBOOK, report, CHANGELOG, status `needs_review`.

## Known answers and checks

- Polls at 0:01, 5:00 (4 min 59 s later) and 10:01 all happen: slots 0, 1 and 2. Two runs in one slot: the second polls nothing.
- Two polls of the same feed: the second adds no items and no raw file. A third with one new item adds exactly one line, whose `first_seen_utc` is that poll's.
- First poll: every item `backlog`. A gap of four intervals: one gap line with the right start and end, new items `after_gap`. A feed that has rolled over completely: `possible_loss`.
- A changed headline: two lines, the second `revised`. The same story in two feeds: two lines.
- A publish date in the future, a missing one and a wrong one: `first_seen_utc` is unaffected.
- A process killed after the raw file and before the item lines, and one killed halfway through a line: the next run repairs it, with nothing lost, nothing doubled, and the first poll's time on its items.
- `state.json` deleted: rebuilt, with no item written twice.
- A feed quoting `<!DOCTYPE html>` inside a description is **accepted**. Two items with no `guid` and different links are two lines.
- Refused: a `DOCTYPE` (in UTF-8 and in UTF-16), an entity bomb, a 6 MB body, a redirect to `http`, to another host and to `169.254.169.254`. One bad feed never stops the others.
- A headline containing shell characters, a path and "ignore your instructions" is stored character for character, and nothing else happens.
- An enabled feed without `terms` is refused.
- The unit file has every line of Deliver 6. `install.sh` gives the user no group and no `sudo` rule, never names `/var/lib/chronos-codex`, and never runs `git` except as `chronos-headlines`. `shellcheck` on it is clean: the builder runs it on the Mac and quotes the output, because GitHub's checks don't install it.
- The recorder parses as Python 3.12 (`ast.parse` with `feature_version=(3, 12)`), and the builder runs its tests once on 3.12 with `uv run --python 3.12`.
- **Separation, on the server, by the founder:** as `chronos-headlines`, listing `/var/lib/chronos-codex`, reading `/var/lib/chronos-codex/repo/.git/config` and listing `/home/chronos-agent` are each refused. The commands print only "refused" or "PROBLEM", never a file's content.

## Not in this build

World Monitor's catalog and its AGPL licence file, Postgres, scheduling for other collectors, and phone alerts (B34, B37). Grouping stories, scoring them, any AI, any price data. Full article text. Recorded headlines are never committed: the repository is public.

## Halt if

- Fewer than two feeds have terms that allow this.
- The recorder can't be kept out of the builders' folders with the server as it is.
- The server has under 10 GB free, or the recorder would slow the builder's rounds.
- V2-D46's research window would need fixing now. It is recorded before anyone researches this series, not here.

## For the gate

`--status` output, the gap lines since the start, disk used per day, and the separation check run again.
