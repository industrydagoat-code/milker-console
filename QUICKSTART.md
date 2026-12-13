# Startup patch 1.3.1
If you already confirmed your destinations, run python3 ~/Milker-StartFix.zip --local. Keep your existing database and backup. No repair or pairing is needed.

# Repair 1.3
Stop the prior copy with Ctrl+C. To post fresh boards once, run python3 ~/Milker-StartFix.zip --repair and confirm only your private destinations. Old cards may remain as snapshots. This restarts the server. After that use --local. Check Terminal for Telegram and Discord status, and Health for audio completion, feed errors and channel status. Settings → Test EXIT DOWN LOSS runs a local labeled test without a trade or chat push. Kalshi outages and Coinbase price age are separate. A backup Kalshi host is tried on transport, server and stale-response failures. No quotes are invented.

# Milker Board 1.2 • Chromebook update

1. Stop the old service with Ctrl+C. Copy Milker-StartFix.zip to Linux files, leaving it zipped. Keep the same Linux user and existing data directory. The first upgrade creates a checked SQLite copy next to the current database at ~/.milker04/paper.sqlite.before-board12. You need enough disk space for that copy.
2. To activate a saved Discord webhook scoreboard, run python3 ~/Milker-StartFix.zip --scoreboard. Check the channel ID and type YES only if it is your private channel. If asked, type calls to turn on additional alerts to the displayed channels. The program starts and prints READY. To start without changing boards, run python3 ~/Milker-StartFix.zip --local instead. Use --local on subsequent launches. If you already use a Python virtual environment, use that same interpreter.

If you need Discord buttons, use the Discord bot setup below instead of the webhook scoreboard. After installing the Python packages and adding your Discord bot to your private channel, run ~/.milker-chat/bin/python ~/Milker-StartFix.zip --interactive. This preserves Telegram settings. Enter the bot token, channel ID and your user ID locally. Confirm the channel. No public key is needed for this mode. Use this same Python environment with --local on future launches.

## What to look for

- BTC live opens automatically on a new layout. The USD chart uses recent Coinbase one-minute closes and spot ticks. BTC 5s, 15s and 30s sample the available tick feed. UP and DOWN 10s sample Kalshi asks. These are observed candles, with possible gaps or partial first and last bars. Spot price can differ from the Kalshi settlement index. Open Health to check the source. The app supports a Coinbase WebSocket with an HTTPS fallback. Kalshi quotes use public HTTPS.
- Classic, Broadcast and Tape left change the panel arrangement independently of the color theme. Drag the glowing divider on landscape screens. Swap tiles using the dotted headings. Workspace supports drag-and-drop on the grid with two-dimensional sizing by the lower-right corners. Extra workspace panels can scroll. Use Panels to hide or add tiles.
- Live trade prints show public executions, the taker's reported YES/NO exposure, trade price and quantity. Kalshi's public trade record does not distinguish equivalent order actions (buy YES vs sell NO; buy NO vs sell YES) or identify a person. Price × quantity is gross contract notional, not verified net spend or fees; the displayed price-implied percentage is not a forecast. Order-book quotes and paper-cost estimates are separate. Signals holds the independent one-unit Live Desk history.
- Market and Signals cards refresh periodically. The countdown is a snapshot. If the host sleeps, messages can remain visible and become stale. Check the Health page for failed delivery. Send /signals in the paired private Telegram chat if another view is selected.
- Direction tracking starts with this update. BUY and SCOUT records are separate and scored by final contract outcome, including calls exited earlier. Counts are shown immediately and historical percentages after 10 finalized calls of that type and direction. This does not measure profit or give a calibrated forecast. Never interpret a 99¢ quote as proof of a 99% success rate.
- Previously recorded runs remain separate. Active learning stays Bitcoin-only. New multi-asset combo entries remain paused.

If you want to change chat delivery, stop the service and run python3 ~/Milker-StartFix.zip --quick instead. Type calls for event pushes when prompted. Keep secrets local.

## Live Desk and Workspace

The main desk is sized for one screen. A, A+ and A++ change text size. Open Workspace directly or under Pages. Drag a title with a mouse or finger and pull the lower-right triangle to resize. Other panels move to make room. Use Panels to add or remove tiles and Undo to reverse a change. Each template has its own saved layout. Auto Save uses this browser, address and device width group. Workspace can scroll for extra panels. Home has three fixed regions. Swap them by dragging a title or tapping two titles.

The chart selector includes Coinbase spot candles and live ticks. Kalshi ¢ shows the midpoint of the sampled UP bid and ask in cents. It is neither the last trade nor a probability. BTC live is the default chart. DOWN ask shows the other side. A persistent public Kalshi connection targets a 650 ms book interval. A separate local request checks for fresh quotes every 350 ms. The displayed age includes an estimate from the server Date header. Three seconds is the stale cutoff. Bot decisions run separately about every two seconds. Spot uses Coinbase WebSocket when available and REST fallback. Neither is the official settlement index. Check Health and feed ages. A thin book, network errors or a gap at rollover can pause quotes. No synthetic gap filling.

The browser attempts the welcome automatically. If Sound pending appears, tap the page or press a key once. Check site sound, device volume and Settings → Demo callouts. Keep one tab open. Callouts follow actual desk conditions, including a local contract move alert for at least 5¢ between consecutive books within 12 seconds, subject to a 45-second movement cooldown. This is separate from a buy. A qualifying paper entry requires continuous history and may happen at most once per contract. There is no promise of regular signals. The dashboard is paper only.

The running server now feeds BTC into new single-market decisions. Prior history, learned state and settlement tracking are retained. Historical tools still include other markets. Thing 1 and Thing 4 keep existing positions but new multi-asset entries are paused. Combos → Browse public listings → Track legs shows a sampled listing separately from positions. Prices are individual selected-side bids, not combo cash-out values. Missing bids stay unpriced. Only final YES/NO results get won/lost marks. A paper exit needs a fresh matching combo quote. Other public categories are for viewing.

## Optional personal review on your own Linux computer

Run python3 ~/Milker-StartFix.zip --my-trades in a separate Terminal. Use a dedicated read-only Kalshi key. Enter the key ID and the path of an owner-only PEM file at the two hidden prompts. Never enter the private key contents or send the file in chat. For example, if the file is named kalshi.pem in Linux files, run chmod 600 ~/kalshi.pem first. Requires OpenSSL 3 and an unencrypted signing file. Do not upload it to a cloud bot.

The local command signs only GET /trade-api/v2/portfolio/fills. It reads up to 500 recent fills across markets each run, keeps BTC 15m fills by fill ID and checks up to 12 pending markets per run using public data. Rerun to update. Data remains in ~/.milker04/private-btc-review.json outside the dashboard and its exports. Protect this file. It contains personal trading history. No private key is stored by Milker. A different key ID requires moving the old review to a separate private location.

Only explicit buy-side records are scored once per market. Markets bought both ways are excluded. Settlement direction does not measure realized returns or explain exits. Missing history or changed API fields can limit coverage. No personal records are used to change bot risk or weights. No private trades or balances are sent to chat.

## Existing chat setup
The quick path reuses --alerts credentials. Answer yes to enable two private Telegram boards. Telegram needs a dedicated bot and the same paired one-to-one chat, no admin or group. Send /menu to retrieve buttons. Only one running process may poll this bot. Notifications are separate. Default quiet mode leaves the in-app feed intact, with zero unsolicited per-event chat pushes. The two scoreboard messages edit in place. Keyboard shortcuts may replace one board at the bottom. Use inline controls to avoid reposting.

The Discord check does a lookup of the saved webhook and prints the server and channel IDs. Only authorize the test or publishing if this is a trusted private channel. The test uses wait=true. HTTP 200 with message ID means Discord accepted a message in the listed channel. Check that channel directly. A device notification is not guaranteed. 404 means a missing webhook or board message. 403 indicates blocked access. 429 means slow down. Reconfigure with --alerts if needed. Lowercase yes works. The two Discord webhook boards are read-only. For interactive Discord controls see advanced setup below. Connecting an interactive bot is optional. Use only one path per channel to avoid duplicate cards.

At the extra messages prompt type calls and press Enter. This groups simultaneous events and skips exact repeats. A reversal or exit can follow a buy immediately. HOLD is local. Final-minute and major trade alerts are limited by round. For an audio check open Settings → Demo callouts to check audio. Use A, A+ and A++ to adjust text. It never forwards the entire market feed. The full event history is still in the dashboard. On later launches use python3 ~/Milker-StartFix.zip --local. Use --check to look up Discord without sending a test. Use --export after a saved cycle for a backup. Settings and credentials stay local. Credentials are outside database exports.



## Advanced setup • optional, replaces quick board settings
# Quantum Computing Milker 1.0 • Chat boards

## Local setup
Use one always-awake Linux host for the bots. Python 3.10+ required. On Chromebook copy Milker-StartFix.zip into Linux files without unzipping. Stop the old service before starting. On the same Linux home the existing paper ledger is reused. A different host requires a verified export and restore first. Never run the same Telegram token on two pollers.

Telegram alone needs no extra Python packages. For both platforms use a private Python environment. Run these in Terminal. If venv is missing on Debian install python3-venv first.

    python3 -m venv ~/.milker-chat
    ~/.milker-chat/bin/python -m pip install "discord.py>=2.5,<3" "websockets>=15,<17"
    ~/.milker-chat/bin/python ~/Milker-StartFix.zip --alerts
    ~/.milker-chat/bin/python ~/Milker-StartFix.zip --boards
    ~/.milker-chat/bin/python ~/Milker-StartFix.zip --local

For Telegram only use python3 instead of ~/.milker-chat/bin/python and skip the first two lines. For cloud mode see START-HERE.txt. Use the same interpreter for every command. --boards saves settings for the next restart. Ctrl+C stops a foreground run. To disable boards run --boards again, skip both and save. Old messages stay visible as snapshots. Check Health and confirm the countdown is advancing.

## Telegram
Create a dedicated bot with https://t.me/BotFather and /newbot. Open the bot's private chat and press Start. Enter the token only into the hidden --alerts prompt. Type pair at the chat ID prompt. Send its code in the same private chat and press Enter in Terminal. Skip Discord webhook if unused. Extra chat pushes are off unless you opt in through --quick. Type YES to authorize optional test messages. If already paired, skip --alerts.
Run --boards. Type YES for Telegram and leave hostname blank unless you have an HTTPS host. Type YES at the final confirmation. Launch. Use /menu to bring back the shortcut keyboard. Telegram can hide the keyboard. Messages do not float. Inline buttons edit existing cards. A keyboard shortcut posts the relevant card at the bottom and attempts to remove its older copy. /market /signals /bots /challenge /positions /performance /brain /health /alerts also work. /start and /dashboard restore the menu. Boards update about every 10 seconds when connected. Telegram must allow getUpdates. A bot using another webhook or polling application will conflict. Do not pair a shared group.

## Discord
Create an application at https://discord.com/developers/applications and get the bot token on Bot. Under Installation choose Guild Install and bot scope. Grant View Channel, Send Messages and Read Message History only. Install via the installation link into a server you manage. Create a private text channel, deny @everyone View Channel and add yourself and the bot. Any member with channel access can read the boards. Developer Mode under Advanced lets you copy your user ID and the channel ID. No privileged message-content intent needed. Leave Interactions Endpoint URL empty for Gateway buttons. Enter bot token, channel ID and user ID in --boards. Only that user can change cards. The separate --alerts Discord webhook is optional for new alert messages. Prefer a different private alert channel.

## Telegram Mini App • optional
The market and research cards work without public hosting. For charts and a running countdown, use a domain you control on an always-on Linux host. Set the DNS A record to the host and only set AAAA if IPv6 is routed. Install Caddy from https://caddyserver.com/docs/install and allow inbound TCP 80/443. Do not expose Milker's desktop port, SQLite files, home folder or port 8791. In --boards give only the hostname, without https:// or path. Milker generates ~/.milker04/Caddyfile. Run Milker and, on a dedicated host with no competing web server, run the following in another terminal.

    sudo caddy run --config "$HOME/.milker04/Caddyfile" --adapter caddyfile

If Caddy is already a service, merge the generated site into its active config, validate and reload it instead. Do not run two proxies. Use Caddy and Milker as supervised services for unattended use. The included milker.service.example is for a user-level systemd manager with the ZIP and venv in that user's home. Keep the account running when logged out. Sleep or trial expiration still stops access. No remote server or domain is included.
Verify https://YOUR-HOST/ in an ordinary browser shows only a prompt. In your paired Telegram private chat tap /menu then Open Milker. Inspect the chart and UP/DOWN ask details. No trading controls are exposed. Signed Telegram data is checked on every snapshot. Sessions expire after an hour. Reopen from chat. Keep initData and server logs private. Do not share the Mini App launch URL with its parameters.

## Checks and privacy
Open Health on the desktop. Check board timestamps and verify they advance in chat. Use BTC and check only two cards update. Use --test for local fixtures and archived replay. Automated tests do not contact your messaging accounts. Local keys in ~/.milker04/channels.json and boards.json are plaintext with owner-only permissions, outside wallet backups. Never upload those files. Remove old cards and revoke keys if a host is no longer trusted. The app makes no real orders. Market prices are timestamped, spot differences are indicative, and confidence is uncalibrated. No claim of continuous, guaranteed or profitable access.

## Voice and stale data checks for 1.2

The Live Desk paper callout remains directly below the chart. Tap it for Signals. The Workspace version is the Live Desk · callouts tile. Move it using its title or add it through Panels. Watching is a state, not a repeated spoken alert. New callouts use automatic voice. The desktop notification quiet schedule and priority no longer suppress spoken desk events. Muting voice is still supported. Health shows the last scheduled voice event. Scheduling is not proof of physical sound output. If Chrome blocks startup sound, tap anywhere once. Keep one active tab and prevent the device from sleeping.

In the old version a call could be marked handled while audio was suspended. The browser now briefly queues unheard calls and skips events 20 seconds old so stale buys are not replayed. A thin book means both sides cannot currently be quoted. The visual stale threshold is still three seconds. Audio waits for sustained changes in feed health. It uses a separate phrase for unavailable sides. Transport retries do not renew the timestamp of an old price. The program cannot guarantee uptime or eliminate differences from the exchange app.

Tap Confidence below the chart for directional history. A dash means there is no calibrated probability. The bar uses the last recorded BUY or SCOUT direction, labeled with its historical settlement accuracy after ten examples. When no call has been recorded, the initial sample count is for BUY UP. Voice announces the call only. W, L and BE count profitable, losing and break-even closes after modeled fees. Missing desk records show a dash.
