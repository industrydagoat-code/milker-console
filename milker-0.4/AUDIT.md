# Quantum Computing Milker 0.4 · implementation and evidence

**Scope.** The handoff and the later duplicate upload had identical SHA-256 values. The ZIP hash begins eaadc1cd5e05. Its internal master matches the loose Markdown (f683e1fb211b). All ten listed hashes verified. See INVENTORY.md for the opening gap matrix. The available complete engine was the older BTC command center. This release rebuilds an independent service, default database, strategies, UI and tests. No historical database, credentials or notification destinations were imported. The unchanged legacy replay and original CSV runs remain separate. The original 34 v0.3 tests were unavailable.

## Implementation map

|Area|Working code and evidence|Limits|
|---|---|---|
|Market ingestion|market.py and streams.py. Four active series and Coinbase USD products live-tested. Kalshi public GET books, series, executions and outcomes. Coinbase matches and REST intervals tested.|No authenticated Kalshi stream. No CF Benchmarks raw index stream. Sampled trades can miss prints.|
|Charts|web/charts.js. Exchange OHLC, match updates, current and local buckets, four intervals, tick view, six chart styles, display-only studies, paired charts.|Source volume can lag. Gaps and partial buckets are not repaired tick by tick. No percentage-overlay study.|
|Terminal|web/ui.js and style.css. Classic default, Command Center, Fusion and four themes. Saved layouts, snapshots, fullscreen, panel order, widths, hide, collapse, chart settings, health.|Model layouts are responsive browser views. No physical tablet or Chromebook was tested. The preview holds one real observation.|
|Alerts|alerts.py. Absolute and rolling ticket screens, widening, tightening, rapid moves, reversal, thin books, endgame, source faults, rollback and spot divergence. Drilldown includes exact sampled record.|No person attribution, account ownership or group inference. No independent burst attribution or complete post-print impact study. Browser sound generation and external routing are optional. Delivery to real devices, Telegram and Discord was not verified.|
|Decision engine|paper.py. Isolated wallets, 4-market ranking, same-market selection, previous-outcome memory, explicit score attribution, scalp routes, entry lock, stop and endgame exits, wallet-level risk, fixed strategy version.|Bounded rules, no calibrated forecasting. Chronological shadow proposals are experiments. No automatic code changes.|
|Peer learning|lab.py. Asset and side specific feedback from prior resolved peer watches. Independent reranking on each bot’s own candidates, logged without changing money. Logs compare successes, harms, misses and uncertainty.|Correlation does not establish prediction. No claim of improvement. Missed alternatives only cover valid competing candidates on the first watch.|
|Challenges|paper.py plus corrected compatibility ledger challenge_bonus_ledger.py. Story viewer and filtered exports use the actual paper events. Costs and fees are nonnegative Python integers. Legacy fractional inputs, booleans and strings are rejected.|The separate compatibility helper is not a second live wallet. No real promotion is assumed. Bonus and route transitions exercised in tests must be distinguished from observed outcomes.|
|Community combos|Both combo bots stop opening ordinary positions at $8 or less. They log the unavailable data reason while shared collection continues.|No verified public posted-community feed, linked poster history, leg-level liquidity or cash-out path. Multivariate market metadata does not establish any of those. No combo fills, leg styling or invented leg cards.|
|Storage and privacy|store.py uses WAL, unique frame timestamps, atomic evidence + wallet + decisions and restart. protect.py verifies an authenticated encrypted restore. app.py binds only 127.0.0.1. Browser data is local.|No hosting, personal integrations, public URL, Google Drive upload, reboot test or unattended uptime assertion. External notifications are opt-in. The health storage total includes local database siblings.|
|Acceptance|evidence/ contains raw aggregate inputs or references, decisions, metrics, test logs and screenshots. The master and concept art are in references/.|Original commercial artwork values do not appear as live data. Unit fixtures never appear in trial reports.|

## Verified source contracts and units

All four series endpoints returned frequency fifteen_min, fee_type quadratic and fee_multiplier 1. Active terms reviewed individually required a simple average of the last sixty index observations at the end versus the starting reference. Contract text and official finalized results take precedence. The service does not infer settlement from Coinbase. One earlier SOL record spells the reference SOLUSD_RTI. Historical parsing normalizes that spelling only. A live unrecognized rule is rejected.

|Asset|Series|Reference code|Coinbase product|
|---|---|---|---|
|BTC|KXBTC15M|BRTI|BTC-USD|
|XRP|KXXRP15M|XRPUSDRTI|XRP-USD|
|ETH|KXETH15M|ETHUSDRTI|ETH-USD|
|SOL|KXSOL15M|SOLUSDRTI|SOL-USD|

The inspected markets all had tapered steps of $0.001 near the ends and $0.01 in the center. Books are represented as integer mills. Inputs finer than that precision are rejected. UP and DOWN represent YES and NO. A UP ask comes from 1 minus the DOWN bid. Only the first five observed bids per side are retained. An execution uses the supplied taker outcome side, matching price and quantity. Its notional is the exposed side's contract price times observed count. 5,000 at 20¢ implies $1,000 before fees with a $5,000 maximum gross payout. This arithmetic example appears only in tests. Real whale alerts are based on sampled trades. The top-one-percent screen needs 100 prior tickets and at least $20. Suppression uses an 8-second interval for like tiers and a longer interval for other conditions.

The fee document checked was effective July 7, 2026. Its general formula rounds the fee plus position cost to a centicent and specifies no settlement fee. M1 applies a separate conservative whole-cent research convention to avoid a permissive fractional ledger. Each simulated unit charges a rounded-up one-contract quadratic fee at the stressed price, with multiplier 1 checked from live metadata. Entry ask rounds up to cents plus 1¢ adverse stress. Exit bid rounds down minus 1¢ stress. A binary settlement pays 100¢ or zero. Fee rounding is more conservative than fractional exchange billing and is **not** a reproduction of an account statement. Static series checks cannot prove absence of individual overrides. Recheck terms before future studies.

## Data defenses and chronology

Quote frames normally run every six seconds plus overruns. There is no exact simultaneous exchange observation. Each book retains its own receipt time, request time and HTTP Date difference. Books must be two-sided, positive, uncrossed, under 10 seconds old at response and still within a 12-second lag allowance at decision. Network and one-sided failures back off. Observations can be absent when the old contract expires before the next is available. Study features use only a matching ticker and earlier observations. The feed records an official outcome only after it is obtained. An earlier sale never uses future settlement. A stopped process cannot know quotes during downtime. A restarted one reloads open tickers and resumes checks.

There are three separate research policies. Autonomous ranks all eligible assets. Assigned rotates one asset per wallet using the UTC window number and bot index. In 100 windows each bot is assigned each asset exactly 25 times. Frozen has the same candidate rules with the own-memory adjustment off. They do not share cash, choices or updates. Each experimental bot is a separate hypothetical observer. Concurrent bids from different bots do not consume a pooled exchange book.

M1 ranks one first direction per eligible window separately from any modeled trades. Thing 1 studies directional movement. Thing 2 favors acceleration. Thing 3 requires an earlier move followed by a measured reversal. Thing 4 requires same-direction depth confirmation. The challenge penalizes spread. Previously resolved studies in the same asset, direction and mode can adjust rank after ten observations. The maximum adjustment is 10 mills. All bots can decline. P1 independently tests using other bots’ prior resolved directions, with duplicate votes from the same ticker and side counted once. P1 was examined after the original historical test and is exploratory. No live policy promotion follows.

The paper wallet has at most one open contract per bot, four entries per UTC window, 30-second cooldown and no entry in the final 30 seconds. A 15¢ ask drop in 90 seconds blocks that side. A 3¢ spread ceiling, fresh book with one unit available, affordability and min(95¢, 10% of available cash) cap apply. A 90–99¢ bid holds against normal profit exits. Downside, rollback or late loss protection can take precedence. Endgame begins at 180 seconds. At $8 or less available with no open position, Things 2 and 3 switch to scalp-only exits at a lower modeled profit threshold. Things 1 and 4 wait for verifiable community data. Amounts reflected by modeled entries count toward the challenge once. Entry fees, exits and credit do not count. When cumulative entry cost reaches $25, the system waits until the outstanding exposure closes, banks remaining cash, grants exactly 2,500 hypothetical cents once and moves subsequent positive closed gains to savings. Credit is distinct from earned profit.

## Historical findings

The original experiments included 24 trade rows on seven distinct markets, excluding copies. Final balances from the main files are $6.0516, $0.0740, $0.2997 and $0.4684. Thing 2's $77.3221 high is in pre-8USD and pre-rebuy backups. Its final run peaked at $13.6650. Combining the high with the final run implies an unsupported path. history/legacy.json stores all nonempty challenge trade CSV snapshots by source path and content hash. The standby Thing 5 archive is not scored.

The v0.3 BTC set had 8/18 UP and 16/19 DOWN matches. The market itself finished DOWN in 26 of 37 rounds, so constant DOWN matched two more outcomes than the model. The first 18 studies had 7/10 DOWN hits. In the last 19 the DOWN calls matched 9/9 while 15 of 19 markets finished DOWN. This was a changing base rate on a small sample. The four-market M1 sample subsequently showed the opposite directional split for Thing 1 (39/51 UP versus 27/49 DOWN). These are different rules, markets and periods. Neither supports a permanent directional bias.

The new replay used 100 consecutive shared quarter-hours, 400 finalized contracts, starting 2026-12-11 14:00 UTC and ending 2026-12-12 15:00 UTC. Responses came from /markets filtered by each series and settled status, followed by /markets/candlesticks in batches of 20 contracts. Only bar ends strictly between each open and close were eligible. The program excluded 195 missing or invalid two-sided readings from 5,600 possible pre-close one-minute observations. Exactly 5,405 remained. Original OHLC, outcome timestamps and URLs are included. No future closes were used. Replaying without sleep is a chronological study, with no claim that every candle would have been published instantly.

|Bot|Autonomous hits / scored|Rotating hits / scored|Frozen hits / scored|First 50 → last 50 autonomous|Peer P1 hits|
|---|---:|---:|---:|---:|---:|
|Thing 1|66/100|58/100|66/100|37 → 29|65|
|Thing 2|66/100|58/100|66/100|37 → 29|65|
|Thing 3|0 scored|0 scored|0 scored|—|—|
|Thing 4|0 scored|0 scored|0 scored|—|—|
|$10 Challenge|64/100|58/100|64/100|35 → 29|64|

One-minute samples cannot resolve Thing 3's within-minute reversal or Thing 4's required depth. Without historical best-level size **all bots rejected fills**. Historical paper profit and scalp recovery effectiveness are unmeasured. A zero cash change is not a break-even trading result. The historical watches for Things 1 and 2 coincide and are not independent evidence. Thing 1 beat assigned in 19 windows and lost in 11, with 70 ties. Thing 2 had 15 wins and seven losses on that paired comparison. The challenge had 16 wins and 10 losses. In the later 50 windows the respective advantages were only one, three and zero hits. All three matched their frozen hit counts. P1 made some selections worse. More same-timeframe depth snapshots and multiple future sessions are needed. None of these observations establishes an edge.

## Source links

- [Kalshi order books](https://docs.kalshi.com/api-reference/market/get-market-orderbook) and [trade records](https://docs.kalshi.com/api-reference/market/get-trades)
- [Kalshi historical bars](https://docs.kalshi.com/api-reference/market/batch-get-market-candlesticks), [WebSocket access](https://docs.kalshi.com/getting_started/quick_start_websockets) and [fee schedule](https://kalshi.com/docs/kalshi-fee-schedule.pdf)
- [Market terms](https://assets.kalshi.com/contract_terms/CRYPTO.pdf) and [multivariate events](https://docs.kalshi.com/api-reference/events/get-multivariate-events)
- [Coinbase stream channels](https://docs.cdp.coinbase.com/exchange/websocket-feed/channels) and [candles](https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-candles)

## Recovery and limits of the original two forward attempts

The 09:15 Chicago run on December 12, 2026 stopped at 09:47:16. Its first two windows closed. The third is partial. The gzip footer was truncated on interruption. Recovered 286 valid frames from flushed blocks. Replaying from a new wallet set reproduced all three saved policy summaries field for field. evidence/interrupted/ preserves the original compressed bytes and summary. The archived first-run decision logs under evidence/interrupted are reconstructed. The top-level logs contain the later completed study. The historical and forward records remain isolated. The five autonomous bots recorded a combined $3.40 closed loss, with open positions at the interruption. A truncated third window is not a complete study.

The fresh 14:00 Chicago attempt had 3 completed windows by the last successful check. The observed rounded autonomous balances at the checkpoint were $9.29, $8.88, $10.26, $8.95 and $9.46. They represent $3.16 combined closed loss, including $2.39 modeled fees. The challenge had $7 eligible volume. The last observed checkpoint covered three full windows and the opening of window four. Raw logs from this second attempt were lost in a workspace rollback, so those figures are observational notes only. They are excluded from the packaged, reproducible logs. Do not add these two sessions together as five successive windows.

The optional one-command runner now stores a self-contained frame and all three decisions on every line, flushes it to disk and replaces the summary atomically. Each run uses its own directory. Inspect missing observations and pending results in summary.json. A clean exit produces a verified wallet ledger. Interruptions are never backfilled.

## Completed acceptance run

A separate clean run covered December 12, 2026, 15:00 through 16:15 Chicago time. The last outcome check completed at 16:15:35. The five consecutive windows included 712 in-window scans and six additional settlement scans. 614 in-window scans had four simultaneously fresh books. All 20 tickers were finalized. Coverage varied, with a longest individual book gap of 150.6 seconds. No observations were interpolated. All 718 recorded frames, three policy event sequences and 15 separate wallet balances were reconciled. See FORWARD-STUDY.md and evidence/reconciliation.json for the results. For the original timestamped observations including local processing times use evidence/Milker-Forward-Study.zip. The separate offline preview is the earlier UI capture with the later study added to the archive panel.

Verified 31 application tests, seven earlier foundation tests, 110 initial build file checksums, and the final manifest on an extracted copy. The headless browser test exercised three templates, four themes, different chart intervals, paired charts, setting persistence, mobile and tablet layouts, and opening the completed forward report. Neither a real-money trade nor an actual external notification was sent.
