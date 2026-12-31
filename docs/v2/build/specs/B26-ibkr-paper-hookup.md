```yaml
id: B26
title: "IBKR paper hookup on the Mac; find the nano contract"
size: S
model: sonnet
who: founder          # by hand on the founder's Mac: the founder's accounts and IB Gateway
needs: [B23]
ticks: 2
touches:
  - v2/spike/pyproject.toml                             # nautilus_trader==1.231.0 becomes nautilus_trader[ib]==1.231.0
  - v2/spike/uv.lock
  - v2/spike/src/chronos_spike/ib_paper.py              # new: the only way the spike connects; paper only
  - v2/spike/src/chronos_spike/find_contracts.py        # new: search, load through Nautilus, write the facts
  - v2/spike/tests/test_ib_paper.py                     # new
  - v2/spike/tests/test_find_contracts.py               # new
  - v2/config/contracts/ibkr_crypto_futures.json        # new: what IBKR says each contract is, with source and date
  - docs/v2/BUILD_NOTES.md
may_modify_tests: []
adds_dependencies: []   # v2/pyproject.toml is unchanged. The spike's own project adds the [ib] extra: nautilus-ibapi==10.45.1, protobuf==5.29.6, defusedxml
```

# B26 — IBKR paper hookup; find the contract

*Spike criterion (e), first half (master doc §9 step 3): can Nautilus's IBKR adapter reach Coinbase's perpetual-style nano Bitcoin contract at all? If it can't, that is an engine-choice problem and stops the spike. Files touched: 8.*

*Amended 30 Dec 2026, after reading this spec against 1.231.0 and running it. Three fixes, equally strict or stricter: the paper check now happens before Nautilus starts, `search` no longer needs the file it creates, and the add-on keeps v2's library versions.*

## Why

Everything after this depends on one contract being reachable. BUILD_NOTES §5 already warns that the adapter's list of futures exchanges has no Coinbase entry. This build finds out by connecting, and writes down what IBKR says the contract is.

## Facts (checked 30 Dec)

**The pinned adapter, 1.231.0** [Certain — run, on Python 3.14 on this Mac, except where marked]:
- The `[ib]` extra installs on Python 3.14 on Apple Silicon, also with B23's pins to v2's library versions in place (98 packages, 30 Dec). The pins stay.
- **The default naming turns a Coinbase contract into a stock.** `ib_contract_to_instrument_id` and back, on a future with an exchange that isn't in the adapter's list:

  | Contract | `IB_SIMPLIFIED` (the default) gives back | `IB_RAW` gives back |
  |---|---|---|
  | `MBTF7` on CME | the same future | the same future |
  | `BIPZ30` on another exchange | **`secType='STK'`**, a stock | the same future |
  | `BITF7` on another exchange | **`secType='STK'`**, a stock | the same future |

  The execution client uses this same conversion when it places an order [Certain — read, `execution.py:676`, `providers.py:250`]. **So every spike connection uses `SymbologyMethod.IB_RAW`.**
- A contract given directly as an `IBContract` through `load_contracts` is accepted, and its venue is the exchange IBKR reports, unless mapped [Certain — read, `providers.py:827`].
- `nautilustrader.io/docs/latest` now describes 2.x, whose IBKR adapter is a new one in Rust with other setting names. Use the installed 1.231.0 source and the `v1.231.0` guide on GitHub (`docs/integrations/ib.md`), never the latest docs [Certain — read].

**The contract**, from the exchange's own filing with the CFTC (26 Jun 2025, `ptc06262524818.pdf`) [Certain — read]: product code BIP, 0.01 BTC, price steps of USD 5 per bitcoin (USD 0.05 a contract), cash settled, first expiry the third Friday of December 2030, trading Friday 5 pm to the next Friday 4 pm Central. `BIPZ30` is the exchange's own symbol for it [Certain — read, Coinbase's API specification].

**Not known** [Guessing until this build]: IBKR's exchange code and symbol for it. IBKR's website refuses automated reading (HTTP 403), so its pages are read in the founder's browser.

**Ports:** IB Gateway paper is 4002, live is 4001 [Certain — read, the adapter's source].

## Steps that need the founder or an account

1. **[FOUNDER — account]** The IBKR paper account exists, and futures permission is approved on the live account it mirrors. Paper permissions copy the live ones [Likely — IBKR support page, search result].
2. **[FOUNDER — browser]** Check that a resident of the founder's province or country may trade Coinbase Derivatives and CME crypto futures at IBKR, and that a paper account may. Paste what the page says.
3. **[FOUNDER — money, level 3b]** Market data for Coinbase Derivatives and CME crypto futures: read the monthly price first, then decide. Data must be subscribed on, or shared to, the paper username. While shared, live and paper can't use it at the same time [Likely — the same page].
4. **[FOUNDER — Mac]** Install IB Gateway (stable), log in to **paper**, and turn on socket clients on port 4002 for this computer only. Leave "Bypass Order Precautions for API Orders" **off** (B28 needs it off).
5. **[FOUNDER — Mac]** Run the two commands in Deliver 3 and paste the output. The account number is removed by the script before it prints.

The build session never sees the password or the two-factor code. The account number stays in an environment variable (`TWS_ACCOUNT`) on the Mac. It never goes in the repository, a report or a pull request: the repository is public.

## Read first

- B23's spec and report. Master doc §9 step 3 (e), V2-D27, BUILD_NOTES §5.
- Nautilus 1.231.0's installed `adapters/interactive_brokers/`: `config.py`, `providers.py`, `parsing/instruments.py`, `common.py`.
- `v2/src/chronos2/costs/venue.py`: `load_venue` refuses any field beyond its five.

## Deliver

1. **`ib_paper.py`: the one way the spike connects.** `paper_configs(client_id)` returns the data, execution and provider settings with `IB_RAW`, port 4002 and the contracts from the JSON file. **`require_paper()` runs first, every time,** for Nautilus and for the plain client alike:
   - It refuses, before connecting, if the port isn't 4002, or if `TWS_ACCOUNT` is missing or doesn't start with `D`, IBKR's prefix for paper accounts [Likely].
   - It then opens a plain `nautilus-ibapi` connection, waits for the list of accounts the Gateway sends on connecting, and closes it. It refuses unless **every** account in the list starts with `D` and `TWS_ACCOUNT` is one of them. No list within 30 seconds is a refusal.
   - Why a separate step: Nautilus checks only that the configured account is in the Gateway's list, and only in the order connection [Certain — read, `execution.py`, `_connect`]. A data-only connection is never checked.

   `require_paper()` needs only the plain client: `ib_paper.py` imports Nautilus inside `paper_configs`, so B28's second program can use the check with no Nautilus loaded. No option turns this off. Client ids come in bands: 11–15 for data, 21–25 for orders, 31–35 for the second connection in B28.
2. **`find_contracts.py search`:** uses the plain client after `require_paper()`, not `paper_configs`, because the JSON file doesn't exist yet. It asks IBKR for contracts matching nano Bitcoin and nano Ether (perpetual-style and one monthly each), Micro Bitcoin and Bitcoin Friday futures. For each it prints exchange, symbol, local symbol, contract id, expiry, multiplier, price step, trading hours and time zone. It places no orders.
3. **`find_contracts.py load`:** loads the chosen contracts through Nautilus and prints each as Nautilus sees it. It then converts each id back to an IBKR contract and checks that it is the same one, still a future.
4. **`v2/config/contracts/ibkr_crypto_futures.json`:** per contract, the fields above, plus initial and maintenance margin as shown on the day. Each has `source` and `read_on`, as the venue files do. The card said to put these in `v2/config/venues/`, but `load_venue` refuses extra fields, and those files hold fees only.
5. **BUILD_NOTES §5:** the `IB_RAW` rule with the table above, and whatever else connecting shows.

## Steps

1. The tests below (red) → `ib_paper.py`, `find_contracts.py` (green), all without IBKR.
2. **The founder's steps 1–4.**
3. **The founder runs `search`.** The JSON file is written from its output. **The founder runs `load`.**
4. Report, CHANGELOG, status `needs_review`.

## Known answers and checks

- Port 4001, 7496 or 7497: refused before any connection. An account id that starts with `U`: refused before any connection. A Gateway whose list holds a `U` account, even beside a paper one: refused, and nothing else is sent. No list: refused. `paper_configs` with no JSON file: a clear error that names `search`.
- Every setting `paper_configs` returns uses `IB_RAW`. The six conversions in the table above are tests, the two wrong ones included: if a later version fixes them, the test says so.
- A saved, made-up set of contract details gives the right JSON. An account number in any output is replaced by `[account]`.
- The multiplier in the JSON equals the one in `ibkr_coinbase_nano_btc.yaml` (0.01) and in the ETH, MBT and BFF files.
- **On the Mac:** `load` shows the perpetual-style nano Bitcoin contract as a future with a 0.01 multiplier and the same contract id going in and coming out. Any difference from the filing (price step, expiry) is stated.

**The spike's tests** run from `v2/spike/`, and no GitHub check runs them. As B23 says: v2's lint covers these files, and before the merge a session that didn't build this runs them on the Mac at the pull request's head commit and posts the commit, the command and the last line. No such comment, or any failure: no merge.

## Not in this build

Any order (B27). Fees and funding (B27). Order precautions (B28). A paid subscription the founder hasn't approved.

## Halt if

- **IBKR's search doesn't find the perpetual-style contract, or Nautilus can't load it even as a direct contract with `IB_RAW`.** This is the engine-choice problem of master doc §9: stop the spike and raise it.
- The founder's residency or account type can't trade it. That is a market question for the founder (level 3d), not something to work around.
- The monthly data price isn't something the founder accepts.
- `v2/pyproject.toml` or `v2/uv.lock` would have to change.

## For the gate

The JSON file, the round-trip check, and the monthly price of the data.
