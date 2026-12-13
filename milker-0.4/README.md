> Original 0.4 documentation. See DESK.md and the root QUICKSTART.md for 0.6.

# Quantum Computing Milker 0.4

A local 15-minute market monitor and paper research terminal. Four public markets, five isolated paper wallets and a coordinating research engine. There is no order entry, real account connection, or path to turn a paper decision into an order. The mascot and Quantum theme are branding. The strategies are explicit rules and bounded statistics, with no claim to calibrated prediction.

## Chromebook or Linux

Extract the ZIP with Files and move the **milker-0.4** directory into Linux files. Use a Linux environment with Python 3.10 or newer. Tested with Python 3.12.16. No administrator privileges or exchange keys required.

1. Open Terminal and run the following.

```sh
cd ~/milker-0.4
python3 -B app.py
```

2. Open **http://127.0.0.1:8765** in Chrome on the same machine. Give the initial data 30–90 seconds. Keep the terminal running. Use **Ctrl+C** to stop.
3. To run all five independent paper bots, stop the monitor and start it again with this flag.

```sh
python3 -B app.py --paper
```

4. Recommended for streaming Coinbase matches and encrypted backups, if Linux already has venv and pip available.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -B app.py --paper
```

Without these optional packages, market monitoring uses REST, with sampled spot ticks and candles. If venv is unavailable the first two commands in step 1 still work. The default is monitor-only on each launch. Restart with --paper to resume the saved wallets and check old results. A monitor-only restart pauses decisions and wallet settlement. Never copy the same running DB to another service. For a fresh run explicitly specify an unused file, e.g. `python3 -B app.py --paper --db "$HOME/.milker04/experiment2.sqlite"`. Keep the first DB. No automatic refill.

**Just exploring?** Open the included Milker-Preview.html directly in Chrome. This is an interactive frozen observation, including historical reports, with no network or service requirement. It cannot place orders or update prices. The separate v0.3 viewer is history/v03.html. The original full handoff and personal historical archives remain separate and untouched.

## How to read the screen

- Market color denotes asset. Green and red indicate UP and DOWN. Kalshi quotes are cents. Coinbase spot charts use US dollars. A countdown is contract time, not a settlement prediction. UTC timestamps. A missing, one-sided, expired or stale book should never be read as a current opportunity.
- Select a chart interval, including Ticks. Adjust styles in Customize chart. Hovering or touching reveals OHLC. Calculated Heikin-Ashi is display only. VWAP is a volume-weighted typical-price estimate from available bars. The forming candle uses incoming spot observations. Volume from an exchange snapshot can lag until refreshed. Sparse prints and skipped buckets are not filled with artificial data. Current local buckets may be incomplete. Ticks are a rolling buffer, not a complete historical trade archive.
- Dual View supports two assets or the same asset twice. The left chart controls the full desk. Open a cross-market alert as the secondary chart. Optional synced pointer uses UTC time. Wider layouts support drag-to-swap by the panel header and resizing from the lower right. Use Custom layout for touch reordering, size, hide/show, undo and reset. The arrow expands a panel in browsers supporting fullscreen. Templates and themes are independent. Snapshots and defaults are local to a browser and device-size class. Auto Save applies to layout edits. A manual default can be saved even with Auto Save off.
- Alerts show a recent sample of observed executions and conditions. Absolute tiers default to $100, $500 and $1,000 in contract stake before fees. To change, prefix the start command with `MILKER_TIERS=150,600,1200`. The relative detector uses prior observed tickets in memory, not a complete exchange history. Alerts group recurring conditions by asset and type. Open one to inspect the original source record. No identity inference.
- Bots shows five individual wallets. Prices and balances in an expanded raw record use **mills of a dollar** for books (400 means 40¢), **cents** for money fields, and UTC seconds for timestamps. A proposed, blocked or directional watch record is not a modeled fill. The net shown is closed P&L. Exit equity also reflects a supported liquidation estimate for an open position. Missing size leaves that estimate blank.
- Brain & Intelligence shows shared studies, prior peer comparison, archives and history filters. Export loads the filtered JSON. Rows preserve the decision timestamp and point to market evidence. Challenge Story steps through recorded simulated decisions. First study scores are independent of exits and P&L. No inferred win probability.
- Health displays book age, requests, error counts, partial spot stream diagnostics and status. The browser refreshes roughly once a second and backend polling continues when hidden. A sleeping Chromebook suspends collection. No 24/7 or remote deployment is included.

## Optional notifications

No outgoing messages are enabled by default. Browser sound and desktop alerts require an awake supported browser and user consent. Test tone is manual. Quiet hours are UTC. External routing is **separate** and should only be enabled for authorized recipients. Environment variables MILKER_TELEGRAM_TOKEN plus MILKER_CHAT or MILKER_DISCORD (Discord webhook URL) configure the local process. MILKER_PRIORITY defaults to 3. MILKER_QUIET_FROM and MILKER_QUIET_TO are UTC hour integers with equal values disabling quiet time. Never put secrets in source, screenshots, command history or the DB. External HTTP status does not prove receipt. No real recipient was contacted during development.

## Backups, restore and rollback

The default path is ~/.milker04/paper.sqlite. Keep it and its WAL on a local private volume. No app writes to earlier databases. An unknown schema is rejected. The Milker v1-to-v2 schema path takes a sibling copy before migration. On rollback stop the process, preserve the current DB, then select a verified copy with its matching code. Old v0.3 migrations were unavailable. To open another port add --port 8766 and use that port in Chrome.

```sh
python3 app.py --backup "$HOME/milker-local-copy.sqlite"
.venv/bin/python protect.py backup "$HOME/.milker04/paper.sqlite" "$HOME/milker-private.qcm"
.venv/bin/python protect.py restore "$HOME/milker-private.qcm" "$HOME/.milker04/restored.sqlite"
python3 app.py --db "$HOME/.milker04/restored.sqlite"
```

Targets must be new. SQLite backup includes committed WAL records. The .sqlite copy is unencrypted. Keep it private. Only the .qcm archive is intended for cloud storage. Encryption uses AES-256-GCM with a separate random salt and nonce, and scrypt with N=65536, r=8, p=1. Use a long unique passphrase kept separately. The helper works in memory and needs local disk and RAM for the copy. It is intended for modest databases. Allow more headroom as your database grows. No Google Drive syncing or public hosting is configured. Leave the HTTP service on loopback. It has no remote authentication. Do not port-forward publicly.

## Reproduce and inspect

```sh
sha256sum -c MANIFEST.sha256
python3 -B -m unittest -v
(cd baseline && python3 -B -m unittest -v)
python3 -B audit.py
```

audit.py replays the packaged samples, checks every archived decision and wallet, then regenerates evidence/reconciliation.json. Run it in a working copy. benchmark.py rebuilds the historical reports from local API responses. Historical input files and provenance are in history/. For a new forward experiment, use a separate copy of the code and an empty evidence output directory. collect.py records public books. forward.py tails that recorder in another process. Use the same host clock. See AUDIT.md for the measured experiment and limitations. No simulated fixtures are mixed into measured data.

Developer-only integration checks use Python Playwright and a Chromium binary. Set CHROME to a compatible local executable if needed. `python3 browser_check.py --live` starts an isolated paper service on loopback, captures data under CHECK_DIR, then exercises UI behavior. Use a new writable private CHECK_DIR. It never modifies the default paper DB. The optional rerun without --live uses the included offline preview. Headless dimensions are not hardware verification.

## New forward studies

The included offline preview contains a frozen dashboard snapshot. Choose Brain & Intelligence → Forward test to see the completed five-window experiment separately. See FORWARD-STUDY.md for the results. For a fresh five-window experiment run this in its own terminal from the extracted folder.

```sh
python3 -B run_trial.py
```

It waits for the next UTC quarter-hour and runs for 75 minutes plus up to 150 seconds for delayed official results. Leave Linux awake and connected throughout. The runner is separate from the dashboard. It prints a new study folder under ~/.milker04 and stores public observations, timestamped decisions for all policies, summary and reconciliation there. To recheck an interrupted run, use python3 -B run_trial.py --check followed by the printed study folder path. A recheck validates recorded frames only. It cannot restore unobserved market activity. The bundled AUDIT.md explains which older run was recovered.
