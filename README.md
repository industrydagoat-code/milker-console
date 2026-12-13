# Milker BTC 15-Minute Research Console

This is a private, paper-only research terminal. It reads public market data and
simulates decisions; it does not connect to a personal Kalshi account or place
orders. The original uploaded ZIP is unchanged.

## Run locally

Requires Python 3.10 or newer. From the extracted repository:

```sh
cd milker-0.4
MILKER_BTC_ONLY=1 python3 -B app.py --paper --db "$HOME/.milker04/milker-console-test.sqlite"
```

Open `http://127.0.0.1:8765` on the same computer. Keep the terminal open while
using it. The explicit database path keeps this test run separate from any
existing Milker history. If market-data access is unavailable, the console
should show waiting/stale status rather than treating old quotes as live.

## Verify the package

```sh
cd milker-0.4
sha256sum -c MANIFEST.sha256
python3 -B -m unittest discover
python3 -B audit.py
```

See [QUICKSTART.md](QUICKSTART.md) for dashboard controls and data definitions,
and [milker-0.4/FORWARD-STUDY.md](milker-0.4/FORWARD-STUDY.md) for the archived
paper-trial results and limitations.
