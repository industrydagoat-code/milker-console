> Archived 0.5 instructions. Use DESK.md for current operation.

# Milker Plus 0.5

## Chromebook
Copy Milker-Plus.zip into Linux files, leaving the ZIP intact. Python 3.10 or newer.
If the old process runs on this computer, stop it first using Ctrl+C in the original terminal or Stop Milker for the desktop launcher. For an older cloud launcher use that ZIP's --stop command on its host. Relaunching while another version owns the database can reopen the old screen.

Run these individually in the Linux Terminal. The first two are optional.

    python3 ~/Milker-Plus.zip --export
    python3 ~/Milker-Plus.zip --alerts
    python3 ~/Milker-Plus.zip --local

Export requires an existing saved cycle. Local runs reuse ~/.milker04/paper.sqlite.
For a different computer transfer a verified export first and follow START-HERE.txt.
Keep the process awake. Open the printed READY URL in Chrome and click Enable voice.
Use Settings for text size, priority, quiet hours, voice test and tone. Select priority 1 to include all fresh market alerts. Paper watches, trades and settlements also speak. Voice requires a working browser speech engine and an active tab. A remote desktop may not forward audio.

## Outbound notifications
Use a dedicated Telegram bot. In Telegram send /newbot to @BotFather and follow the prompts. Open the created bot and press Start. In Discord open Server Settings, Integrations, Webhooks, create a webhook for your chosen channel and copy the URL. Never share the token or webhook. In --alerts paste the webhook, Telegram token and chat ID when asked. Type pair for chat ID to get a one-use code to send privately to your bot. A bot already managed by a webhook or another polling process may need a manually entered chat ID. Entries stay hidden. Enter preserves a setting, a dash removes one. Choose 1 for all priorities and type YES only to send one real test per configured channel. Confirm in both apps. Restart after changing settings.
Local secrets are plaintext in ~/.milker04/channels.json with mode 0600. Never share this file. Database exports omit it. Configuration is per host and only loaded by the Plus ZIP launcher. No incoming chat commands.

## What changed
Live Desk and research tabs use current data. v0.3 replay and the old preview remain historical. Use dotted handles to swap panels. Settings and snapshots are per browser, port and screen class. The order book remains an internal input to paper fills. The public tape and bot ledger are separate.
10-min SIM observes existing paper wallets for ten minutes. It does not create a second ledger. The $10 Challenge has its own page. Recovery net tracking starts with this build. The public combo scanner samples the first 50 open multivariate events every 90 seconds, accepts only relevant legs and cannot establish community authorship. Combo fills stay blocked.
M1.1 penalizes net losses after at least ten distinct comparable entry windows with closed trades, with a maximum ten-point ranking reduction. Penalties never increase risk limits. No claims of profitability or calibrated forecasts. The archived study and audit use M1.0. They do not validate the new policy.
