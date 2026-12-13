# Milker · five-window paper study

December 12, 2026 · 21:00:00–22:15:35 UTC · 5/5 quarter-hours elapsed with joint coverage. 718 scans. 20 official outcomes observed. All wallets began separately with $10 in simulated cash.

Each recorded frame was replayed in timestamp order. The saved decisions matched exactly. A separate accounting check reconciled accepted entries and exits to observed prices and wallet balances. The comparison counts hypothetical one-contract fills, with adverse price stress and conservative whole-cent fees. No real trades occurred.

## Results

|Policy|Entries|Closed|Wins|Losses|Closed net|Modeled fees|
|---|---:|---:|---:|---:|---:|---:|
|auto|96|96|28|68|−$6.65|$3.59|
|assigned|89|89|31|58|−$4.98|$3.34|
|frozen|96|96|28|68|−$6.65|$3.59|

Autonomous ranks eligible markets. Assigned rotates a fixed market per wallet and window. Frozen uses autonomous selection with memory adjustment off. Positions in different wallets can overlap. Dollar sums never pool spendable balances.

### Autonomous results

|Bot|Cash|Closed net|Fees|Open|First directions matched / scored|
|---|---:|---:|---:|---:|---:|
|Thing 1|$8.60|−$1.40|$0.67|0|3/5|
|Thing 2|$8.73|−$1.27|$0.71|0|3/5|
|Thing 3|$7.72|−$2.28|$0.78|0|4/5|
|Thing 4|$8.72|−$1.28|$0.76|0|2/5|
|$10 Challenge|$9.58|−$0.42|$0.67|0|2/5|

The challenge accumulated $11.41 of $25 in simulated entry volume. Credit awarded was $0.00. Savings were $0.00.

First directional watches can disagree with the sign of closed P&L because the bots can exit early and pay modeled costs. Watches across bots often overlap. Five windows cannot establish a repeatable advantage.

## Coverage and missing data

|UTC start|BTC|XRP|ETH|SOL|All four / scans|Longest gap|Elapsed|
|---|---:|---:|---:|---:|---:|---:|---|
|21:00:00|136|133|140|140|132/145|60.4s|yes|
|21:15:00|127|131|132|135|127/143|63.6s|yes|
|21:30:00|123|116|117|118|114/139|123.8s|yes|
|21:45:00|130|119|125|116|111/142|150.6s|yes|
|22:00:00|138|130|132|136|130/143|65.3s|yes|

Each row counts fresh two-sided quote samples. The longest gap is measured across any single asset including elapsed boundaries. This quotes-only study is separate from the prior interrupted runs and demo snapshots.

## Reproduction

From the study folder run this with Python 3.10 or newer.

    python3 -B verify-study/run_trial.py --check .

This reruns all three policies and checks each recorded decision against the raw observations. Inspect verified.json. Money fields are cents and contract prices are mills. All timestamps are UTC seconds. Verification runs offline.

## What explained the loss

The five autonomous wallets started with $50 in total and closed at $43.35. Their first directional calls matched 14 of 25 observed outcomes, but individual paper trades closed profitably only 28 times out of 96. These metrics have different denominators and horizons. Some bots chose the same coin at the same time. The observations do not represent 25 independent trials.

|Component|Contribution across 96 closed trades|
|---|---:|
|Observed bid exit or official payout minus observed entry ask|−$1.135|
|Adverse stress and whole-cent price rounding|−$1.925|
|Modeled entry and exit fees|−$3.590|
|Combined paper net|−$6.650|

This accounting bridge keeps sub-cent precision to reconcile raw book prices. It is not a claim about real exchange fills. Simulated costs account for most of the loss. Removing both cost adjustments would still leave a negative subtotal.

|Asset|Entries|Closed net including fees|
|---|---:|---:|
|BTC|22|−$1.89|
|XRP|15|−$1.58|
|ETH|18|−$1.86|
|SOL|41|−$1.32|

The autonomous group finished $1.67 below rotating assignment. Frozen and adaptive policies were identical because the largest comparable prior group at any eligible decision contained two results, below the ten required for the adjustment. This session did not evaluate whether the adjustment helps when active.

Thing 3 had four correct first watches in five windows and just one profitable exit across 20 positions. Three of those positions used reversal scalping recovery on SOL, with net changes of +4¢, −14¢ and −14¢. Neither combo wallet entered a community position. Count the actual entry route from position.mode. The raw event mode reports the wallet's available-cash state, which can cross $8 while money is committed. That field alone does not prove an entry used recovery. The UI uses the position route for open and closed trade rows.

A stronger test would collect more nonoverlapping sessions, compare identical timestamped books with the memory threshold actually reached, and attribute differences to eligibility, fees and exits before changing a rule. The history contains no support for enabling live-money actions.
