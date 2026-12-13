# Bitcoin update verification

Current instructions are in QUICKSTART.md at the archive root. Older audit and launch files refer to earlier releases. Launch the ZIP directly for BTC mode. The standalone research modules retain the multi-market universe for older tests.

The previous six-second cycle could wait on other assets and settlement requests. The new live loop restricts contract polling and spot subscriptions to BTC and reads settlement futures when complete. Market-response latency still limits cadence. In a short public network smoke test, BTC contract bids changed, the Coinbase WebSocket delivered trades and a thin book appeared near expiry. The browser displayed both Coinbase ticks and the Kalshi midpoint. A second test sampled 300 public combo listings and opened a four-leg listing. These observations do not establish uptime or profitability.

The earlier voice path started unarmed and could miss desk calls without explicit activation. The new path attempts playback on load, retries on user interaction, announces feed state and runs independently from message routing. Browser policy and device sound settings can still prevent audio.

Browser checks covered 1366×768, 1280×640, 1024×600, 960×540, 800×1200 and 1180×720 at three text levels. They measured default Live Desk overflow, not every possible user layout or error message. A drag, resize, reload and audio decode check passed in Chromium. No physical device, private key, real channel or personal account was used. Personal signing used disposable local keys. The archived test runs are not new forward results.

## 1.1 quote transport

The public BTC book now uses an independent persistent HTTPS connection with five levels per side and reconnect backoff. The browser reads this separately from the wallet and chart history. In one short Chromium run with 28 samples, time since local quote receipt measured 620 ms median and 951 ms maximum. This excludes exchange-side delays and is not a target guarantee. The displayed age also adds an estimate from the HTTP Date header. These are public REST readings, not an authenticated Kalshi WebSocket. Neither midpoint nor ask should be compared to a last trade or a USD index.
