> Current chat setup is in the root QUICKSTART.md. This guide refers to the previous ZIP filename.

# Milker Desk 0.6 | Paper only

On Chromebook copy Milker-Desk.zip into Linux files. Python 3.10+ required.
Stop the previous server using Ctrl+C or its stop command before launching. Keep existing history.
Run each command separately. Export only if you already have saved data.

    python3 ~/Milker-Desk.zip --export
    python3 ~/Milker-Desk.zip --local

Same Linux home reuses ~/.milker04/paper.sqlite. A cloud host uses its own home.
For cloud setup or restoring on a different host see START-HERE.txt. Open the printed READY address on the host running the program. Use its private browser for remote access. Verify v0.6 in the footer. Keep the host awake.

Press Enable voice in one tab and listen for the test phrase. Settings offers device or bundled speech at up to 100 percent, subject to system volume. Default bundled clips are generated using meSpeak. Use priority 1 or 2 for scouts and holds. Browser audio needs an active tab and a user gesture. A remote browser may mute audio. Only independent desk calls carry speech. Historic bot alerts are not spoken.

For outgoing Discord or Telegram, stop the local service and run

    python3 ~/Milker-Desk.zip --alerts

Use a dedicated Telegram bot created through @BotFather and /newbot. Press Start in the bot conversation. In Discord use Server Settings, Integrations, Webhooks, Copy Webhook URL. Paste locally at the hidden prompts. Enter retains a previous value, a dash removes it. Type pair for the chat ID and send the displayed code to the private bot chat. Priority 2 includes desk scouts and holds plus market warnings. Type YES only to authorize real test delivery. Check both apps. Restart with --local. Credentials are private plaintext in ~/.milker04/channels.json, omitted from exports. No bot trades are sent in this version. General market notices remain available externally.

## Reading the desk

Top tiles show one independent paper unit per asset and round at most. The desk uses actual Kalshi contract prices. Coinbase spot is supplemental. At least 40 seconds of contiguous observations within the same ticker are needed. Scout watches a two-cent or larger midpoint move. A buy requires at least three cents and a confirming latest move of at least one cent, plus the price, spread, depth, fee and rollback guards. Stressed entries add one cent after rounding and modeled fees. Exit marks subtract one cent and fees. Positive marks are estimates, never banked profits. Reversals, 9-cent targets, 12-cent downside triggers or 20 seconds remaining request modeled exits if supported. Missing prices can prevent an exit. Official outcomes close remaining units. Desk sample bars are not probabilities.

Things 1 and 4 track aligned sets of actual crypto legs by trend and short impulse. At least two eligible legs are required. These unpriced studies score all legs at official resolution. They cannot create money or imply a community post. Every 90 seconds the service samples up to 50 public multivariate events. It checks books for open positions and up to two matching-universe listings per pass. Only an exact matching set with compatible expiry, standard fee metadata, supported book depth and affordability can enter as one modeled combo. No RFQ or real order is sent. There may be no eligible combos. Things 2 and 3 scalp momentum and reversals at every positive balance. Prior open positions continue until closed. The $10 mission remains separate. No recovery switch.

Paper cash out requests one exit for the next scan within 15 seconds, at no worse than the displayed net proceeds. Check the feed for a confirmed SELL. Automatic strategy exits and settlements continue independently. Manual interventions affect performance. All wallets keep their own history and costs. Existing scalp ranking penalties after ten comparable windows are experimental.

Reproduce the retrospective check with python3 -B replay_desk.py in the extracted source directory. See desk-check.json. This uses 718 past frames from five rounds, with no combo books. The preview HTML and v0.3 replay are archived versions. The 10-minute SIM observes current wallets. The 100-window audit reports older policies. No new profitability or confidence claim.
