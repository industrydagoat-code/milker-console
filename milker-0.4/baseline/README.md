# BTC Quantum Intelligence Terminal — foundation v0.1
Offline-first, **alerts/paper simulation only**. No live orders, API keys, or authenticated trading.
Run `python3 -m unittest -v` inside this directory. Python 3.9+ standard library.
Implemented: 15-minute UTC round alignment; 15-cent/90-second rollback gate; four-buy persistent round limit; insufficient-evidence abstention; 90–99 cent HOLD recognition; SQLite event ledger; $10 challenge accounting helper.
Not implemented or verified: live Kalshi feeds, contract settlement/fee calculations, historical backtest, calibrated probabilities, notification delivery, web/mobile dashboard, automated 24/7 hosting.
Historical samples from the Grok export are too small to establish profitable strategies. The 10-sample minimum is a screening floor, NOT proof of an edge. Price-only alerts and P/L accounting must not be mistaken for actual fills.
Next: import and audit original bot ZIP/CSV files; reconcile trade results; integrate read-only market feeds with retries, clock drift checks, and replay fixtures; build dashboard; deploy to cloud only after tests.
