# Review of the registered development run

## Decision

Close the positive-premium rule. Using the same capital base on both legs, the gross gain on completed trades averaged 23.70 basis points. After 14.88 basis points of fees there were 8.82 basis points available for slippage. Modeled slippage averaged 38.39 basis points, for a net loss of 29.58 basis points per completed trade. Only 24 of 149 completed trades finished positive. The median return was −0.4282%.

The break-even constant slippage per fill for these completions is about 4.43 basis points. To reproduce it, sum gross plus funding minus fees on completed rows, divide by the corresponding total modeled **floor** slippage, then multiply by 10 basis points. The fixed 10 basis point diagnostic was specified in advance. This break-even arithmetic is descriptive and assumes the exact same fills.

## Failure modes

- There were 245 attempts across 37 UTC dates and 20 swaps. BABYDOGE accounted for 137 attempts, including 64 of the 84 missed entries. The 161 filled positions included 149 completed exits, of which 43 took extra minutes to fill.
- Eleven attempts could not find an active exit in the permitted window, ten on BABYDOGE and one on SRM. SWRV once crossed the short high-price stress threshold. Under the registered rule all 12 lost the entire reserved amount. This deliberately severe proxy does not estimate actual liquidation or salvage proceeds.
- The 12 penalties contributed −4.8980 percentage points to the −5.0778% average across **all** attempts. The accounting contribution from completed trades was −0.1799 percentage points after dividing by all 245 attempts. Misses contributed zero. Completed trades alone are a selected subset and cannot replace the registered result.
- Candle closes can be asynchronous, and observed turnover does not guarantee a fill at the close. Slippage is a proxy. The test is conditional on the historical archive, has no compounding or position overlap limits and makes no annual portfolio claim. A separate order-book experiment would need to establish simultaneous executable quotes and capacity.

## Reproducibility

The local pre-registration is `103eeeed773e26bf42fe098b7fea6ee7a127c599`. The evaluated revision is `a97aeb6be6a0b728881faaea851d4156a5f5acba`. The spec stayed unchanged. The first 1,440 bars of history are required at each month boundary. The last 36 minutes are reserved for exit. The final archive ends at 16:00 UTC on May 31, 2023. Neither previous holdout was used.

The study verified the manifest and 33 inputs and identified 163 swap IDs with spot history. 158 had funding mappings, including 57 historical aliases. BTT, BTTOLD, GLMR, LEND and SUN were excluded. The signal scan covered 19,285,219 eligible pair-minutes.

The 15 synthetic tests passed. The primary run and replay produced identical files with these SHA-256 digests.

| File | SHA-256 |
|---|---|
| report.json | `5d8dd31e857ca84a4aa44b70d51385bdd214001999ccc930a2e242fc80c41232` |
| controls.npy | `bc074c512b5b4f6fb74b40e4d8d9356152e2706ae8a3c57a6a15d37c63a03ccd` |

The separate audit passed 4,826 checks. It recomputed signal conditions on recorded events, exits, fees, funding, slippage and net returns with a scalar calculation. It also checked the day bootstrap and strict wins using the saved controls. It shares the archive loader and does not independently search every non-event or redraw the entire control matrix.

## Implementation review

OpenCode v2.6.4 used `aimlapi-cli/deepseek/deepseek-v4-pro-0813`. Eight self-contained tasks covered the engine, tests, data adapter, controls, runner, separate audit and report. The initial data adapter confused alias status with pairing eligibility. A second DeepSeek pass corrected it before scoring. Reviewer changes included terminal labels, point-in-time checks, vectorized screening, identity counts, report labels, the audit and integration fixtures. The model was supplied instructions and code interfaces. Private credentials and market records were excluded from the prompts.

OpenCode logged 22,498 input tokens, 17,221 output tokens and 181,737 reasoning tokens across eight requests. Billing was not independently checked. Raw responses and study artifacts remain local under ignored `runs/`.
