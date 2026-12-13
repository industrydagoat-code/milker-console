# Quantum BTC 15m • Unified Intelligence Command Center v0.3

Private public-data monitor for Kalshi KXBTC15M. Python 3.13 and SQLite, no runtime packages or credentials. Live orders, account access and actionable recommendations do not exist. Research scores do not establish a profitable strategy.

## Start here

Open **BTC-replay.html** in a browser with JavaScript enabled. This standalone file needs no server. It shows 37 historical rounds and an additional **Depth capture** at the end of the selector. That capture is a frozen public feed with actual depth and trade data. Its ledger is independent of the earlier archive. The timer is frozen at the observation time. If local HTML is blocked, run the offline server.

From the extracted folder on Linux, choose ONE command.

```sh
# Local offline replay with a temporary database
python3.13 -B kxbtc_engine.py --replay

# Monitor public markets, no challenge
python3.13 -B kxbtc_engine.py

# Optional paper ledger only, default $10 and 100% reserve
python3.13 -B kxbtc_engine.py --challenge
```

Open http://127.0.0.1:8765 in a browser on that computer. Stop with Ctrl+C. Only run one process per database. Use DASHBOARD_PORT for a different loopback port. Add --once to collect a single observation or run the archive without a server. The code never starts a hosted service automatically.

## Explore

- **Live desk** shows public quotes, strike, time left, simultaneous contract midpoints, a BTC dollar chart, displayed depth, sampled executions and separate events. Hover or touch candles for OHLC and BTC volume. Choose 1m, 5m, 15m or 1h. Use Indicators, +/− and expand. Blue and gold lines are EMA20 and estimated VWAP. Volume is BTC. The two price profiles are Coinbase BTC resting sizes. Kalshi ladders and plots use cents. The two venues are asynchronous.
- **Signals** includes a text filter, net changes to the visible book and expandable executions with ID, price, time, side and quantity. The ≥100 toggle filters prints only. A DOWN taker is buying DOWN exposure. Book changes cannot identify individual cancellations. No claim of complete trade coverage.
- **Intelligence, risk and performance** separate implied midpoint, descriptive reliability and paper performance. Scores use official outcomes. Results for the whole archive are retrospective even when selecting an earlier snapshot. Pattern memory is frozen at the study time. The screen shows the subset in the recent 80 rounds. Sources & math explains metrics. The illustrated AI win rates are intentionally absent.
- **Opportunities** allows side, quantity and slippage changes. Evaluate the cost at displayed levels and read the locked reasons. Stress testing is illustrative only. The preview never records a fill. **Research** filters the four recorded experiments. Thing 5 remains an excluded backup.
- **Mobile** uses Home for the overview, Chart for both charts and flow, Alerts for event history, Analytics for evidence, outcomes and signals, and Settings. Secondary navigation opens the paper preview, risk, performance, bots and simulation. More data appears below the fold. Tables scroll inside their panels.
- **Layout** uses the settings icon. Select Dark, Light or Quantum, density, side widths, glow intensity and reduced motion. On desktop drag ribbon instruments, expand their widths, collapse or click their titles. Layout is saved in this browser if local storage is available. No private account information is required.
- **Alerts** are off by default. Enable sounds and choose event classes, volume and optional quiet hours using device-local time. After reloading use a preview to activate browser audio. Preview is manual and can play during quiet hours. Grant permission separately for desktop notifications. System events persist even when muted. The live tab picks one new event by priority per refresh with a five-second interval, plus disconnect handling. Replay and capture never push. Qualified tone is preview-only. An awake supported tab is necessary. No external delivery was enabled.

## Simulation

To customize an empty ledger, use an isolated database and integer amounts.

```sh
KXBTC_DB="$HOME/.kxbtc/paper-03.sqlite3" python3.13 -B kxbtc_engine.py --challenge --principal-cents 1000 --reserve-pct 100
```

Restart with the same path and omit --challenge to pause commitments. Open studies can still settle. Principal and reserve percentage cannot change after the first paper commitment. The simulation mirrors one eligible WATCH observation per contract at most. It never submits BUY calls. It uses the existing conservative whole-cent study model documented in AUDIT.md. Available cash is principal plus realized net minus reserved gains and pending costs. The reserve applies to cumulative positive realized results rounded up to cents. Unreserved realized gains can replenish available cash. Quantity stays fixed at one. The stress test does not enable full-balance risk. No spendable real funds exist.

## Upgrade and backup

Stop v0.2 first. Use local persistent storage, readable only by the service user. Default path is ~/.kxbtc/kxbtc_history.sqlite3. If v0.2 used another location, set KXBTC_DB to that absolute path. No production DB is shipped. For rehearsal or manual backup use SQLite's backup API, including committed WAL data.

```sh
python3.13 -B - <<'PY'
import sqlite3,time
from contextlib import closing
from kxbtc_engine import DB_PATH
src=DB_PATH.resolve()
dest=src.with_name(src.name+'.backup-'+str(time.time_ns()))
if not src.is_file(): raise SystemExit("No existing history")
dest.touch(mode=0o600,exist_ok=False)
with closing(sqlite3.connect(src.as_uri()+'?mode=ro',uri=True)) as old, closing(sqlite3.connect(dest)) as new:
    old.backup(new)
    assert new.execute('pragma integrity_check').fetchone()[0]=='ok'
print(dest)
PY
```

First open of an existing pre-v3 database creates and integrity-checks a sibling .before-v03-* backup before extension. New tables are additive. Do not use the independent foundation ledger. To roll back, stop v0.3, copy the verified backup to a fresh path, and point v0.2 at that copy. Preserve both originals. No in-place downgrade. Keep database archives private. For Google Drive, upload only a closed, encrypted backup and its checksum to a restricted location. Keep the key separately. Never sync live SQLite/WAL files, original notification topics, credentials or service configuration. Test restoration on a new path.

## Private remote operation

No cloud deployment or uptime guarantee is included. The app accepts only localhost/127.0.0.1 Host values. Do not expose 8765. A private remote desktop or SSH tunnel on a trusted host can forward loopback, for example

```sh
ssh -N -L 127.0.0.1:8765:127.0.0.1:8765 user@your-private-host
```

Open the loopback URL on the client. Ctrl+C ends forwarding. For a phone use a provider-authenticated private desktop or an identity-aware HTTPS gateway over a private network. Require MFA, restrict access to your identity, terminate TLS with a valid certificate and forward only to 127.0.0.1:8765 with Host rewritten to localhost. Reject unauthenticated requests before proxying. Firewall all direct inbound access to the service. Verify denied access from a signed-out device before relying on it. The Python app itself has no remote authentication.

For continuous collection on a provider supporting persistent Linux storage, background processes and a user manager that survives logout, put the application in ~/terminal-v0.3. Check the example Python path, verify manual startup first and stop the test process. Optional systemd commands on that host only

```sh
mkdir -p ~/.config/systemd/user
cp kxbtc.service.example ~/.config/systemd/user/kxbtc.service
systemctl --user daemon-reload
systemctl --user enable --now kxbtc.service
systemctl --user status kxbtc.service
curl --fail http://127.0.0.1:8765/health
journalctl --user -u kxbtc.service -n 40
```

Stop and disable with `systemctl --user disable --now kxbtc.service`. Confirm fresh rows after logout, failed-process restart and reboot. Check that status is live and auxiliary is ok. Replay is labeled separately. Monitor outages, disk space, daily backups and restore checks independently. The permanent ledger grows. A supervisor alone does not guarantee notifications or keep a sleeping cloud host running.

## Verify the downloaded build

```sh
sha256sum -c MANIFEST.sha256
python3.13 -B -m unittest -v
python3.13 -B kxbtc_engine.py --replay --once
python3.13 -B export_replay.py
```

Optional browser checks use Python Playwright and /usr/bin/chromium. Run `python -B browser_check.py` from the package directory. It writes screenshots. No dependency installation is needed for normal use. The root audit and comparison PDF describe measured limits. The original ZIP, five-bot archive and live database remain outside this code release.
