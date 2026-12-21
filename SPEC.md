# Lab 4 | Spot and perpetual convergence

Local pre-registration. One development run and one exact replay. The prior labs' published findings and coverage checks are known. No Lab 4 outcome has been computed. No tuning or holdout access. No orders or exchange API calls.

## Inputs

Only the sibling pump lab's stage-0-dev-v2 snapshot with manifest SHA-256 b350b8929f450ed974efe49881f05a548d133fb1aeac81fc5b81cff3c9637300. Reuse Lab 3 archive.verify, check_times, identities and its 15 monthly partitions from 2022-03 through 2023-05. Check every consumed file. UTC end exclusive 2023-05-31 16:00. For simpler streaming, reset within each UTC month. Reserve 1,440 minutes of warm-up and 36 minutes for exit. No cross-month entries, no trade past the end. Earlier data is out of scope.

Pair IDs from spot_pair.parquet at each bar open using half-open intervals. Require the identical specific swap and spot IDs throughout the trailing 1,440 bars. Preserve delisted IDs and use the same exact-match and unique #OLD# funding alias mapping as Lab 3. Record exclusions without filtering on later prices. All data needed after selection must come from those same IDs. Never substitute a relisted coin.

## Signal

Use dense UTC minute grids. i indexes the last fully completed signal bar. T is its close in epoch minutes. The following eligibility rules also define the random timing pool.

- All 1,440 preceding bars including i must exist on both legs with the unique pair mapping. Require at least 1,000,000 USDT of spot quote turnover over those bars, at least 25,000 in the last 60, and at least 1,000 in each of i-1 and i. Require positive perpetual contracts in each of i-1 and i. Both legs need positive closes. No contract-to-coin inference.
- T modulo 480 must lie in [5,440] inclusive. Thus no scheduled eight-hour settlement lies inside a planned trade, even with delayed exit. At least 36 further minutes must remain in this partition. This calendar rule uses no future observations.
- Signal if both i-1 and i have P/S - 1 >= 0.015 (compare P >= 1.015*S), with P the perpetual close and S the spot close. Take the first eligible occurrence. Require at least 60 minutes between accepted signals on that swap including unfilled attempts. No early exit, signal reversal, smoothing or extra thresholds.

## Execution

Enter at the close of i+1. If either leg lacks a positive price, spot turnover below 1,000 or no contracts traded, count a missed entry, return zero, no retry. Target exit i+31. Take the first close in i+31 through i+36 satisfying the same fill rule on both legs. After a fill any missing paired bar through actual exit, absent exit or perpetual high >=1.99 times the entry perpetual close from i+2 through actual exit incurs a full unit loss on reserved capital. Record as terminal stress. No substitutions or deletion. Volume gates approximate fills without depth.

Each independent event buys 100 USDT of spot at the reference close and shorts the identical base quantity q=100/S_e. Reserve 100+q*P_e USDT. Compute simple returns on reserved capital. Let D=S_e+P_e. For a completed trade:

- Gross convergence = ((P_e-S_e)-(P_x-S_x))/D. Price levels matter. No residual directional quantity is intended.
- Costs = sum across four fills of price times (taker fee + adverse slippage), divided by D. Taker rates 0.001 spot, 0.0005 perpetual. Slippage per fill = max(0.001, 0.10*(high-low)/close) on that instrument in that fill minute. Use additive costs. Report also the fixed 10 bp slippage floor diagnostic, with no effect on the decision.
- Include actual funding in (entry close, actual exit close] even if delayed. Sum signed rate times last closed perpetual price at or before each payment divided by D. Positive rates benefit the short. Net = gross + funding - costs. Record premiums at signal, entry and exit. For terminal events report net and stress -1, zero component values otherwise. For misses record zero components. No mid-trade adjustments.

## Controls and gates

The unit is an event, no portfolio simulation or annualization. Include misses as zero and terminal stresses at -1. Use monthly blocks only for data loading. For each signal, uniformly draw from eligible minutes of the exact same two instruments in the same UTC month and UTC clock hour of T on a different UTC date. Use no premium test, cooldown or future availability filter for controls. Include ordinary pump minutes. Apply identical execution. If no alternatives, retain signal in primary and omit it only from both sides of the matched comparison. Require >=90% matched.

Order events by month, full swap ID, full spot ID, i. For each matched event take 1,000 draws with replacement from ascending eligible minutes using a single numpy default_rng(2026122104) and integers(0,len(pool),size=1000). Compare the matched mean net to each schedule mean strictly. Resample all distinct UTC signal dates with replacement, preserving whole dates and their event counts, 10,000 draws of the same number of dates, sorted dates, numpy default_rng(2026122105). Use the linear 2.5th percentile of the resampled event means.

PASS only with >=200 filled entries (including terminal events), >=40 distinct signal dates, >=90% entry fill rate, zero terminal events, positive mean net across attempts, positive mean net on each side of 2022-10-15 00:00 UTC, positive bootstrap lower bound, matched coverage >=90%, >=951 of 1,000 controls beaten, and no single swap >25% of attempts. Empty or undefined gates fail. Report counts, fees, slippage, funding, gross and net means, premium decay and concentration. A positive result only motivates separate order-book validation. A failure closes this rule.

## Reproduction and review

Run python -m pytest -q, python study.py --out runs/primary and python study.py --out runs/replay using the Lab 3 Python 3.11 environment from the pump lab. Freeze code before running. Verify synthetic boundary cases and independent cash flows. Require byte-identical report JSON, preserve logs and document failed checks. External model calls are for implementation and documentation only. Delegate through OpenCode using the requested DeepSeek model, self-contained prompts and synthetic examples.
